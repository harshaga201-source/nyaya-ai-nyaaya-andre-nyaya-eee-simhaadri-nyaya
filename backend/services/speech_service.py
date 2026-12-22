"""Speech-to-text with automatic spoken-language detection.

Engine order:

1. Gemini multimodal audio (best quality) when ``GEMINI_API_KEY`` is set.
2. Local whisper.cpp (fully offline). A dedicated multilingual pass names the
   spoken language acoustically, then a language-specific Indic Whisper
   fine-tune writes the transcript. The fine-tunes are much more accurate for
   Hindi, Marathi, Tamil, Telugu, Kannada, Malayalam and Gujarati than the
   general multilingual model.
3. No engine - the client falls back to the browser SpeechRecognition API.

Accuracy notes
--------------
* Beam search and temperature fallback stay enabled. The previous CLI flags
  (``-bs 1 -nf -mc 0``) forced greedy decoding with no recovery and produced
  wrong spellings on exactly the short legal questions citizens ask.
* Voice activity detection (Silero VAD) trims silence so the decoder does not
  hallucinate words during pauses.
* Language identification uses the small multilingual model's acoustic
  detector. The tiny/base detector confidently named Urdu for short Hindi
  clips; the small detector does not.
* We never fabricate a transcript. If no engine can read the clip, the result
  is an empty transcript and the UI asks the citizen to type.
"""

from __future__ import annotations

import json
import logging
import os
import re
import shutil
import subprocess
import tempfile
import threading
import wave
from pathlib import Path
from typing import Any, Dict, Optional, Tuple

from backend.config import BASE_DIR
from backend.services.language_service import (
    SUPPORTED_LANGUAGES,
    detect_language,
    detect_script,
    expected_script,
    normalize_language_code,
)

logger = logging.getLogger(__name__)

_TOOL_DIR = Path(os.getenv("WHISPER_CPP_DIR") or (BASE_DIR / "tools" / "whisper"))

# Multilingual models, best first. Used for English, for languages without a
# dedicated fine-tune, and as the safe fallback for every language.
_TRANSCRIBE_MODEL_PREFERENCE = (
    "ggml-small.bin",
    "ggml-medium-q5_0.bin",
    "ggml-base.bin",
    "ggml-tiny.bin",
)

# Acoustic language identification. The small model is markedly more reliable
# than base/tiny on 2-5 second citizen questions.
_LID_MODEL_PREFERENCE = ("ggml-small.bin", "ggml-base.bin", "ggml-tiny.bin")

# Monolingual Indic Whisper fine-tunes (IIT Madras / vasista22 family, q5_1).
# Each one is ~181 MB and loads in about a second.
_FINE_MODELS: Dict[str, str] = {
    "hi": "ggml-hi-small.bin",
    "mr": "ggml-mr-small.bin",
    "ml": "ggml-ml-small.bin",
    "ta": "ggml-ta-small.bin",
    "te": "ggml-te-small.bin",
    "kn": "ggml-kn-small.bin",
    "gu": "ggml-gu-small.bin",
    # No vasista22 Bengali checkpoint exists; this is the BengaliAI medium
    # fine-tune converted to GGML (q5_0). Slower than the small models but the
    # multilingual model produced punctuation noise for Bengali.
    "bn": "ggml-bn-medium-q5_0.bin",
}

_VAD_MODEL_NAME = "ggml-silero-v5.1.2.bin"

# Punjabi has no whisper.cpp fine-tune, and the multilingual model transliterates
# it into Devanagari or English. AI4Bharat's IndicConformer Punjabi CTC model is
# run through a small helper because onnxruntime has no wheel for the backend's
# Python 3.15. The helper is optional: without it Punjabi voice input falls back
# to the browser recognizer instead of returning a wrong transcript.
_PUNJABI_DIR = BASE_DIR / "tools" / "punjabi"
_PUNJABI_SCRIPT = BASE_DIR / "scripts" / "punjabi_asr.py"
_punjabi_python_cache: Optional[list] = None
_punjabi_python_checked = False
_punjabi_lock = threading.Lock()

_DETECT_RE = re.compile(
    r"auto-detected language:\s*([a-zA-Z]{2,3})\s*\(\s*p\s*=\s*([0-9.]+)\s*\)"
)

_NOISE_RE = re.compile(
    r"\[(?:blank_?audio|silence|music|inaudible|noise|applause|laughter)\]|"
    r"\((?:music|silence|inaudible)\)|[\u266a\u266b]",
    re.IGNORECASE,
)


def _find_executable() -> Optional[str]:
    for name in ("whisper-cli.exe", "main.exe", "whisper-cli", "main"):
        for candidate in (
            _TOOL_DIR / name,
            _TOOL_DIR / "Release" / name,
            _TOOL_DIR / "build" / "bin" / name,
        ):
            if candidate.is_file():
                return str(candidate)
    return shutil.which("whisper-cli") or shutil.which("main")


def _usable_model(path: Path) -> bool:
    # The smallest whisper checkpoint is ~59 MB (base q5). A partial download
    # crashes the decoder, so require a plausible minimum.
    return path.is_file() and path.stat().st_size > 20 * 1024 * 1024


def _find_model(preference: Tuple[str, ...] = _TRANSCRIBE_MODEL_PREFERENCE) -> Optional[str]:
    explicit = os.getenv("WHISPER_CPP_MODEL")
    if explicit:
        path = Path(explicit)
        if not path.is_absolute():
            path = _TOOL_DIR / explicit
        if _usable_model(path):
            return str(path)

    if not _TOOL_DIR.is_dir():
        return None
    for preferred in preference:
        candidate = _TOOL_DIR / preferred
        if _usable_model(candidate):
            return str(candidate)
    models = [
        path
        for path in sorted(_TOOL_DIR.glob("ggml-*.bin"))
        if _usable_model(path) and "silero" not in path.name.lower()
    ]
    return str(models[0]) if models else None


def _find_fine_model(language: str) -> Optional[str]:
    name = _FINE_MODELS.get(normalize_language_code(language))
    if not name:
        return None
    path = _TOOL_DIR / name
    return str(path) if _usable_model(path) else None


def _find_vad_model() -> Optional[str]:
    path = _TOOL_DIR / _VAD_MODEL_NAME
    # Silero VAD is under 1 MB, so it cannot use the transcription-model
    # minimum. It only has to exist and be plausible.
    if path.is_file() and path.stat().st_size > 100_000:
        return str(path)
    return None


def _punjabi_files_ready() -> bool:
    return (
        (_PUNJABI_DIR / "model.onnx").is_file()
        and (_PUNJABI_DIR / "tokenizer_pa.model").is_file()
        and _PUNJABI_SCRIPT.is_file()
    )


def _find_punjabi_python() -> Optional[list]:
    """Return a Python interpreter that can import onnxruntime, if any.

    Prefers an explicit ``PUNJABI_PYTHON`` setting, then the Windows launcher
    for Python 3.11 (onnxruntime has wheels for 3.11 but not for 3.15 yet),
    then any python3.11 on PATH.
    """
    global _punjabi_python_cache, _punjabi_python_checked
    if _punjabi_python_checked:
        return _punjabi_python_cache
    _punjabi_python_checked = True

    candidates = []
    explicit = os.getenv("PUNJABI_PYTHON")
    if explicit:
        candidates.append([explicit])
    launcher = shutil.which("py")
    if launcher:
        candidates.append([launcher, "-3.11"])
    for name in ("python3.11", "python311"):
        found = shutil.which(name)
        if found:
            candidates.append([found])
    candidates.append(
        [str(Path.home() / "AppData" / "Local" / "Programs" / "Python" / "Python311" / "python.exe")]
    )

    for command in candidates:
        if not Path(command[0]).exists() and shutil.which(command[0]) is None:
            continue
        try:
            probe = subprocess.run(
                [*command, "-c", "import onnxruntime, sentencepiece, librosa, soundfile, numpy"],
                capture_output=True,
                timeout=60,
            )
        except Exception:  # noqa: BLE001
            continue
        if probe.returncode == 0:
            _punjabi_python_cache = command
            return _punjabi_python_cache
    _punjabi_python_cache = None
    return None


def punjabi_available() -> bool:
    return bool(_punjabi_files_ready() and _find_punjabi_python())


def _transcribe_punjabi(audio_path: str) -> Optional[Dict[str, Any]]:
    """Run the IndicConformer Punjabi helper; None when it is unavailable."""
    interpreter = _find_punjabi_python()
    if not interpreter or not _punjabi_files_ready():
        return None

    command = [*interpreter, str(_PUNJABI_SCRIPT), audio_path, "--model-dir", str(_PUNJABI_DIR)]
    # Loading a 470 MB model is memory-hungry; serialize requests rather than
    # running several copies at once.
    with _punjabi_lock:
        try:
            proc = subprocess.run(
                command, capture_output=True, text=True, encoding="utf-8",
                errors="replace", timeout=180,
            )
        except subprocess.TimeoutExpired:
            logger.warning("Punjabi helper timed out")
            return None
    if proc.returncode != 0:
        logger.warning("Punjabi helper failed: %s", (proc.stderr or proc.stdout or "")[-400:])
        return None
    raw = (proc.stdout or "").strip().splitlines()
    if not raw:
        return None
    try:
        payload = json.loads(raw[-1])
    except Exception:  # noqa: BLE001
        logger.warning("Punjabi helper returned invalid JSON: %s", raw[-1][:200])
        return None
    transcript = _clean_transcript(str(payload.get("transcript") or ""))
    if not transcript:
        return None
    return {
        "text": transcript,
        "confidence": float(payload.get("confidence") or 0.0),
        "model": "indicconformer-pa",
    }


def _available() -> bool:
    return bool(_find_executable() and _find_model())


def engine_status() -> Dict[str, Any]:
    from backend.services.gemini_service import gemini_service

    gemini_ready = gemini_service.client is not None
    local_ready = _available()
    if gemini_ready:
        engine = "gemini"
    elif local_ready:
        engine = "whisper.cpp"
    else:
        engine = "none"
    model = _find_model()
    lid_model = _find_model(_LID_MODEL_PREFERENCE)
    fine = {code: Path(path).name for code in _FINE_MODELS if (path := _find_fine_model(code))}
    return {
        "server_stt": engine != "none",
        "engine": engine,
        "model": Path(model).name if model else None,
        "detect_model": Path(lid_model).name if lid_model else None,
        "fine_models": fine,
        "vad": bool(_find_vad_model()),
        "punjabi_helper": punjabi_available(),
        "gemini": gemini_ready,
        "local_ready": local_ready,
        "auto_detect": True,
        "languages": list(SUPPORTED_LANGUAGES),
    }


def warmup_async() -> None:
    """Cheap startup probe: report the engine without doing any work."""
    status = engine_status()
    if status["server_stt"]:
        logger.info(
            "Speech engine ready: %s (%s, LID: %s, Indic fine-tunes: %s, VAD: %s) - automatic language detection enabled",
            status["engine"],
            status.get("model") or "cloud",
            status.get("detect_model") or "cloud",
            len(status.get("fine_models") or {}),
            "on" if status.get("vad") else "off",
        )
    else:
        logger.warning(
            "No server speech engine. Voice uses the browser recognizer; "
            "run scripts/setup_speech.py to enable offline auto-detect."
        )


def _clean_transcript(text: str) -> str:
    cleaned = (text or "").strip()
    cleaned = re.sub(r"^```(?:json)?|```$", "", cleaned, flags=re.MULTILINE).strip()
    cleaned = re.sub(r"^\s*(transcript|text)\s*[:\-]\s*", "", cleaned, flags=re.IGNORECASE)
    cleaned = _NOISE_RE.sub(" ", cleaned)
    cleaned = re.sub(r"\s+", " ", cleaned).strip()
    cleaned = re.sub(r"\s+([,.;:!?।])", r"\1", cleaned)
    return cleaned.strip().strip('"').strip()


def _wav_duration_seconds(path: str) -> float:
    try:
        with wave.open(path, "rb") as handle:
            frames = handle.getnframes()
            rate = handle.getframerate() or 16000
            return frames / float(rate)
    except Exception:  # noqa: BLE001
        return 0.0


def _audio_suffix(audio_bytes: bytes) -> str:
    """Whisper.cpp sniffs content, but a correct extension avoids ambiguity."""
    if audio_bytes[:4] == b"RIFF":
        return ".wav"
    if audio_bytes[:4] == b"OggS":
        return ".ogg"
    if audio_bytes[:4] == b"\x1a\x45\xdf\xa3":
        return ".webm"
    if b"ftyp" in audio_bytes[:20]:
        return ".m4a"
    if audio_bytes[:3] == b"ID3" or audio_bytes[:2] in (b"\xff\xfb", b"\xff\xf3", b"\xff\xf2"):
        return ".mp3"
    return ".wav"


def _looks_degenerate(text: str) -> bool:
    """Catch repetition loops such as 'सारिलिलिलिलि...' from weak decodes."""
    value = (text or "").strip()
    if len(value) < 20:
        return False
    if re.search(r"(.)\1{9,}", value):
        return True
    # The same 6-character chunk appearing many times means the decoder is stuck.
    counts: Dict[str, int] = {}
    for index in range(0, max(0, len(value) - 6)):
        chunk = value[index : index + 6]
        counts[chunk] = counts.get(chunk, 0) + 1
    return bool(counts) and max(counts.values()) >= 6


def _thread_count(share: int = 1) -> int:
    cpu = os.cpu_count() or 4
    # Leave headroom for uvicorn/translation and for a parallel LID pass.
    return max(2, min(8, (cpu // max(1, share)) - 1))


def _run_whisper(
    executable: str,
    model: str,
    audio_path: str,
    language: str,
    out_base: str,
    translate: bool = False,
    detect_only: bool = False,
    use_vad: bool = False,
    timeout: int = 240,
) -> str:
    """Run whisper.cpp once and return its console output ('' on failure)."""
    cmd = [
        executable,
        "-m", model,
        "-f", audio_path,
        "-l", "auto" if detect_only else language,
        "-t", str(_thread_count()),
    ]
    if detect_only:
        # Print the detection line (no -np here) and exit after one encoder pass.
        cmd.append("-dl")
    else:
        cmd += [
            # Keep beam search and temperature fallback at their defaults: the
            # old greedy flags (`-bs 1 -nf -mc 0`) were a major accuracy loss.
            "-sns",          # suppress non-speech tokens
            "-ojf",          # full JSON with token probabilities
            "-of", out_base,
            "-nt",
            "-np",
        ]
        vad = _find_vad_model() if use_vad else None
        if vad:
            cmd += ["--vad", "-vm", vad, "-vt", "0.5", "-vspd", "250", "-vsd", "300"]
        if translate:
            cmd.append("-tr")

    try:
        proc = subprocess.run(
            cmd,
            cwd=str(Path(executable).parent),
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout,
        )
    except subprocess.TimeoutExpired:
        logger.warning("whisper.cpp timed out after %ss (lang=%s)", timeout, language)
        return ""

    combined = (proc.stdout or "") + (proc.stderr or "")
    if proc.returncode != 0:
        logger.warning(
            "whisper.cpp failed (code %s, lang=%s): %s",
            proc.returncode,
            language,
            combined[-500:],
        )
        return ""
    return combined


def _read_json(out_base: str) -> Dict[str, Any]:
    """Read whisper.cpp's full JSON: text, language and mean token probability."""
    json_path = out_base + ".json"
    if not os.path.isfile(json_path):
        return {"text": "", "language": None, "confidence": 0.0}
    try:
        with open(json_path, "r", encoding="utf-8", errors="replace") as handle:
            payload = json.load(handle)
    except Exception as exc:  # noqa: BLE001
        logger.warning("Could not read whisper JSON: %s", exc)
        return {"text": "", "language": None, "confidence": 0.0}

    segments = payload.get("transcription") or []
    text = _clean_transcript("".join(segment.get("text", "") for segment in segments))

    probabilities = []
    for segment in segments:
        for token in segment.get("tokens") or []:
            value = token.get("p")
            if isinstance(value, (int, float)) and 0.0 <= value <= 1.0:
                raw = str(token.get("text") or "")
                if raw.startswith("[_") or raw.startswith("<|"):
                    continue
                probabilities.append(float(value))
    confidence = sum(probabilities) / len(probabilities) if probabilities else 0.0

    language = (payload.get("result") or {}).get("language")
    return {
        "text": text,
        "language": normalize_language_code(language) if language else None,
        "confidence": confidence,
    }


def _detect_spoken_language(executable: str, audio_path: str) -> Tuple[Optional[str], float]:
    """Acoustic language ID using the small multilingual model (~5 s)."""
    model = _find_model(_LID_MODEL_PREFERENCE)
    if not model:
        return None, 0.0

    output = _run_whisper(
        executable, model, audio_path, "auto", "", detect_only=True, timeout=90
    )
    match = _DETECT_RE.search(output)
    if not match:
        return None, 0.0

    code = normalize_language_code(match.group(1))
    probability = float(match.group(2))
    if code not in SUPPORTED_LANGUAGES:
        return None, probability
    return code, probability


def _choose_language(hint: str, detected: Optional[str], probability: float) -> str:
    """Combine the UI language (a soft hint) with acoustic identification.

    The citizen's selected UI language is a useful tiebreaker for the
    Devanagari pair (Hindi/Marathi) and for Urdu, which is acoustically close
    to Hindi. It never overrides a clear acoustic result for a different
    language: someone can keep the UI in English and still speak Tamil.
    """
    detected = detected if detected in SUPPORTED_LANGUAGES else None
    hindi_family = {"hi", "mr"}

    if hint in SUPPORTED_LANGUAGES:
        if hint == "ur" and detected in {"ur", "hi"}:
            return "ur"
        if hint in hindi_family and detected in hindi_family:
            return hint
        if detected and detected != hint and probability >= 0.55:
            return detected
        if hint == "en" and detected and detected != "en" and probability >= 0.45:
            return detected
        return hint

    if detected:
        return detected
    return "en"


def _transcribe_once(
    executable: str,
    audio_path: str,
    language: str,
    tmp_dir: str,
    tag: str,
    prefer_fine: bool = True,
) -> Dict[str, Any]:
    model = (_find_fine_model(language) if prefer_fine else None) or _find_model()
    if not model:
        return {"text": "", "confidence": 0.0, "model": ""}
    base = os.path.join(tmp_dir, f"result-{tag}")
    _run_whisper(
        executable,
        model,
        audio_path,
        language,
        base,
        translate=False,
        use_vad=True,
    )
    result = _read_json(base)
    result["model"] = Path(model).stem.replace("ggml-", "").replace(".bin", "")
    return result


def _transcribe_english(
    executable: str, audio_path: str, language: str, tmp_dir: str, tag: str
) -> Dict[str, Any]:
    """Last-resort semantic read: translate any language into English."""
    model = _find_model()
    if not model:
        return {"text": "", "confidence": 0.0, "model": ""}
    base = os.path.join(tmp_dir, f"english-{tag}")
    _run_whisper(
        executable,
        model,
        audio_path,
        language,
        base,
        translate=True,
        use_vad=True,
    )
    result = _read_json(base)
    result["model"] = "multilingual+translate"
    return result


def _script_ok(text: str, language: str) -> bool:
    """True when the transcript is written in the expected script."""
    if not text:
        return False
    expected = expected_script(language)
    if not expected:
        return True
    written = detect_script(text)
    if expected == "latin":
        # Latin-script output is acceptable for English, and also for a
        # romanised Indic query (common in chat-style speech).
        return written in (None, "latin")
    return written == expected


def _looks_useful(text: str, language: str) -> bool:
    if len(text.strip()) < 2:
        return False
    if _looks_degenerate(text):
        return False
    return _script_ok(text, language)


def _transcribe_with_gemini(
    audio_bytes: bytes, mime_type: str, language_hint: str
) -> Optional[Dict[str, Any]]:
    from backend.services.gemini_service import gemini_service

    if gemini_service.client is None:
        return None

    try:
        from google.genai import types

        if language_hint == "auto":
            instruction = (
                "Listen to this audio. Identify the spoken language and transcribe it "
                "exactly in its own native script.\n"
                "Supported language codes: en, hi, mr, bn, gu, pa, ta, te, kn, ml, ur.\n"
                'Reply with strict JSON only: {"language": "<code>", "transcript": "<verbatim text>"}'
            )
        else:
            instruction = (
                f"Transcribe this audio verbatim in the language with code '{language_hint}' "
                "(use its native script).\n"
                'Reply with strict JSON only: {"language": "'
                + language_hint
                + '", "transcript": "<verbatim text>"}'
            )

        response = gemini_service.client.models.generate_content(
            model=os.getenv("GEMINI_CHAT_MODEL", "gemini-2.5-flash"),
            contents=[types.Part.from_bytes(data=audio_bytes, mime_type=mime_type), instruction],
        )
        raw = (response.text or "").strip()
        if not raw:
            return None

        language = ""
        transcript = ""
        try:
            match = re.search(r"\{.*\}", raw, re.DOTALL)
            payload = json.loads(match.group(0) if match else raw)
            language = str(payload.get("language") or "")
            transcript = _clean_transcript(str(payload.get("transcript") or ""))
        except Exception:  # noqa: BLE001
            transcript = _clean_transcript(raw)

        if not transcript:
            return None

        detected, confidence, method = detect_language(transcript, language_hint)
        code = normalize_language_code(language)
        if code not in SUPPORTED_LANGUAGES:
            code = detected
        return {
            "transcript": transcript,
            "language": code,
            "engine": "gemini",
            "confidence": round(max(confidence, 0.85), 3),
            "method": method,
        }
    except Exception as exc:  # noqa: BLE001
        logger.warning("Gemini transcription failed: %s", exc)
        return None


def _transcribe_with_whisper_cpp(
    audio_bytes: bytes, language_hint: str
) -> Optional[Dict[str, Any]]:
    executable = _find_executable()
    primary_model = _find_model()
    if not executable or not primary_model:
        return None

    tmp_dir = tempfile.mkdtemp(prefix="nyaya-stt-")
    audio_path = os.path.join(tmp_dir, "speech" + _audio_suffix(audio_bytes))
    try:
        with open(audio_path, "wb") as handle:
            handle.write(audio_bytes)

        duration = _wav_duration_seconds(audio_path)
        if 0 < duration < 0.25:
            return {
                "transcript": "",
                "language": "en",
                "engine": "whisper.cpp",
                "confidence": 0.0,
                "method": "too-short",
            }

        hint = language_hint if language_hint in SUPPORTED_LANGUAGES else "auto"

        # Stage 1 - acoustic language identification (~5 s on CPU).
        detected, probability = _detect_spoken_language(executable, audio_path)
        language = _choose_language(hint, detected, probability)
        if language not in SUPPORTED_LANGUAGES:
            language = "en"

        # Punjabi: Whisper has no reliable Punjabi fine-tune and transliterates
        # into Devanagari/English. Use IndicConformer when its helper runtime is
        # present; otherwise return an honest empty transcript so the client
        # falls back to the browser recognizer instead of showing wrong text.
        if language == "pa":
            punjabi = _transcribe_punjabi(audio_path)
            punjabi_text = (punjabi or {}).get("text") or ""
            if punjabi_text and _script_ok(punjabi_text, "pa") and not _looks_degenerate(punjabi_text):
                confidence = float((punjabi or {}).get("confidence") or 0.0)
                if hint != "auto" and language == hint:
                    confidence = max(confidence, 0.85)
                return {
                    "transcript": punjabi_text,
                    "language": "pa",
                    "engine": "indicconformer",
                    "confidence": round(max(0.0, min(1.0, confidence)), 3),
                    "method": "indicconformer-pa+gurmukhi",
                    "lid_language": detected,
                    "lid_confidence": round(probability, 3),
                }
            return {
                "transcript": "",
                "language": "pa",
                "engine": "whisper.cpp",
                "confidence": 0.0,
                "method": "no-punjabi-model",
                "lid_language": detected,
                "lid_confidence": round(probability, 3),
            }

        # Stage 2 - language-specific fine-tune where available; otherwise the
        # multilingual model. Both keep beam search, fallback and VAD enabled.
        result = _transcribe_once(executable, audio_path, language, tmp_dir, "primary")
        transcript = result.get("text") or ""
        method = f"whisper.cpp+{result.get('model') or 'multilingual'}"

        # If the fine-tune gave a poor decode (wrong script, repetition,
        # empty), retry once with the general multilingual model. A fine-tune
        # occasionally fails on code-mixed speech ("helmet ka challan"). When
        # there is no fine-tune for the language, the first pass already used
        # the multilingual model, so a second identical run would only waste
        # time.
        has_fine = _find_fine_model(language) is not None
        if has_fine and not _looks_useful(transcript, language):
            retry = _transcribe_once(
                executable, audio_path, language, tmp_dir, "retry", prefer_fine=False
            )
            retry_text = retry.get("text") or ""
            if retry_text and (
                not transcript
                or _looks_degenerate(transcript)
                or (_script_ok(retry_text, language) and not _script_ok(transcript, language))
            ):
                transcript = retry_text
                method = f"whisper.cpp+{retry.get('model') or 'multilingual'}"

        # Stage 3 - if the text is still unusable, ask for the English meaning.
        # This is a semantic fallback, not a fabricated translation: the
        # transcript shown is what the model actually heard.
        if transcript and not _looks_useful(transcript, language):
            english = _transcribe_english(executable, audio_path, language, tmp_dir, "fallback")
            english_text = english.get("text") or ""
            if english_text and not _looks_degenerate(english_text):
                transcript = english_text
                method = "whisper.cpp+translate"

        if not transcript:
            return {
                "transcript": "",
                "language": language,
                "engine": "whisper.cpp",
                "confidence": 0.0,
                "method": "no-speech",
            }

        # Resolve the final language from the transcript's own script when the
        # acoustic pass was ambiguous. This catches e.g. Devanagari output for
        # a clip the detector called Urdu.
        text_lang, text_conf, text_method = detect_language(transcript, language)
        if text_lang in SUPPORTED_LANGUAGES and text_lang != language:
            if _script_ok(transcript, text_lang):
                language = text_lang
                method = f"{method}+{text_method}"

        if hint == "auto":
            confidence = probability if probability else text_conf
        else:
            confidence = max(probability if detected == language else 0.0, 0.9 if language == hint else 0.75)

        return {
            "transcript": transcript,
            "language": language,
            "engine": "whisper.cpp",
            "confidence": round(max(0.0, min(1.0, confidence)), 3),
            "method": f"{method}+{detect_script(transcript) or 'script:unknown'}",
            "lid_language": detected,
            "lid_confidence": round(probability, 3),
        }
    except Exception as exc:  # noqa: BLE001
        logger.warning("Local speech transcription failed: %s", exc)
        return None
    finally:
        try:
            shutil.rmtree(tmp_dir, ignore_errors=True)
        except Exception:  # noqa: BLE001
            pass


def transcribe_audio(
    audio_bytes: bytes,
    mime_type: str = "audio/wav",
    language_hint: str = "auto",
    auto_detect: bool = True,
) -> Dict[str, Any]:
    """Transcribe audio and identify the spoken language.

    Returns transcript / language / engine / confidence. When no engine can
    run, ``transcript`` stays empty - the client must never receive a
    fabricated sentence.
    """
    hint = normalize_language_code(language_hint)
    if not auto_detect and hint in SUPPORTED_LANGUAGES:
        effective_hint = hint
    elif hint in SUPPORTED_LANGUAGES and hint != "auto":
        # Treat the UI language as a hint even in auto mode; the acoustic pass
        # still overrides it when the citizen clearly speaks another language.
        effective_hint = hint
    else:
        effective_hint = "auto"

    result = _transcribe_with_gemini(audio_bytes, mime_type, effective_hint)
    if not (result and (result.get("transcript") or "").strip()):
        result = _transcribe_with_whisper_cpp(audio_bytes, effective_hint)

    if result and (result.get("transcript") or "").strip():
        if not auto_detect and effective_hint in SUPPORTED_LANGUAGES:
            result["language"] = effective_hint
        result["auto_detected"] = auto_detect
        return result

    return {
        "transcript": "",
        "language": effective_hint if effective_hint in SUPPORTED_LANGUAGES else "en",
        "engine": "none",
        "confidence": 0.0,
        "method": "unavailable",
        "auto_detected": auto_detect,
    }
