"""Punjabi speech-to-text helper (IndicConformer CTC, ONNX).

whisper.cpp has no Punjabi fine-tune and its multilingual model transliterates
Punjabi into Devanagari or English, which is unusable. AI4Bharat's
IndicConformer Punjabi model is accurate, but its ONNX runtime wheel is not
published for the backend's Python 3.15. This helper is therefore run as a
subprocess with any Python that has ``onnxruntime``, ``sentencepiece``,
``librosa``/``soundfile`` and ``numpy`` installed (Python 3.11 in our setup).

Usage:
    python punjabi_asr.py <audio-file> [--model-dir DIR]

It prints one JSON object: {"transcript": "...", "confidence": 0.93}
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

SAMPLE_RATE = 16000
N_FFT = 512
WIN_LENGTH = 400
HOP_LENGTH = 160
N_MELS = 80
PREEMPHASIS = 0.97
LOG_GUARD = 2 ** -24


def _features(audio_path: str):
    import librosa
    import numpy as np

    audio, _ = librosa.load(audio_path, sr=SAMPLE_RATE, mono=True)
    if audio.size == 0:
        return None
    audio = np.append(audio[0], audio[1:] - PREEMPHASIS * audio[:-1])

    window = np.hanning(WIN_LENGTH + 1)[:-1]  # periodic Hann
    padded = np.pad(audio, N_FFT // 2, mode="reflect")
    frames = []
    for start in range(0, len(padded) - WIN_LENGTH + 1, HOP_LENGTH):
        frame = padded[start : start + WIN_LENGTH] * window
        frames.append(np.abs(np.fft.rfft(frame, n=N_FFT)))
    if not frames:
        return None

    spectrum = np.stack(frames, axis=0).T
    mel_filters = librosa.filters.mel(sr=SAMPLE_RATE, n_fft=N_FFT, n_mels=N_MELS)
    mel = mel_filters @ spectrum
    mel = np.log(mel + LOG_GUARD)
    mel = (mel - mel.mean(axis=1, keepdims=True)) / (
        mel.std(axis=1, keepdims=True) + 1e-5
    )
    return mel.astype(np.float32)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("audio")
    parser.add_argument(
        "--model-dir",
        default=str(Path(__file__).resolve().parent.parent / "tools" / "punjabi"),
    )
    args = parser.parse_args()

    model_dir = Path(args.model_dir)
    model_path = model_dir / "model.onnx"
    tokenizer_path = model_dir / "tokenizer_pa.model"
    if not model_path.is_file() or not tokenizer_path.is_file():
        print(json.dumps({"transcript": "", "confidence": 0.0, "error": "model missing"}))
        return 1

    import numpy as np
    import onnxruntime as ort
    import sentencepiece as spm

    features = _features(args.audio)
    if features is None:
        print(json.dumps({"transcript": "", "confidence": 0.0, "error": "empty audio"}))
        return 0

    tokenizer = spm.SentencePieceProcessor(model_file=str(tokenizer_path))
    vocab_size = tokenizer.get_piece_size()

    session = ort.InferenceSession(
        str(model_path), providers=["CPUExecutionProvider"]
    )
    log_probs, _ = session.run(
        None,
        {
            "processed_signal": features[None, :, :],
            "processed_signal_length": np.array([features.shape[1]], dtype=np.int64),
        },
    )

    frame_probs = log_probs[0]
    blank = int(frame_probs.shape[-1]) - 1
    best = frame_probs.argmax(axis=-1)

    token_ids = []
    previous = None
    for token in best:
        token = int(token)
        if token != previous and token != blank and token < vocab_size:
            token_ids.append(token)
        previous = token

    transcript = tokenizer.decode(token_ids).strip()
    confidence = float(np.exp(frame_probs.max(axis=-1)).mean())
    print(
        json.dumps(
            {
                "transcript": transcript,
                "confidence": round(max(0.0, min(1.0, confidence)), 3),
            },
            ensure_ascii=False,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
