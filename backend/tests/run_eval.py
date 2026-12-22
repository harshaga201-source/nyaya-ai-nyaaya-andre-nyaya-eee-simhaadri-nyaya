"""NyayaSathi legal accuracy, grounding and presentation evaluation.

Each benchmark item is answered through the same path the citizen uses
(``rag_service.answer_query``). The harness checks:

* Retrieval: cited ``section_number`` values (exact, normalised) include the
  expected provisions, optionally all of them.
* Grounding: every citation comes from an allowed Act family where specified,
  and there are never more than five citations.
* Presentation: the answer is in the requested language, carries the plain
  language headings for that language, the mandatory disclaimer, any required
  terms, the cited section labels, and no prompt leakage.
* Refusals: genuinely out-of-scope questions return zero citations, the
  language-specific refusal sentence, the Tele-Law helpline 14454 and the
  disclaimer.
"""

from __future__ import annotations

import argparse
import json
import logging
import re
import sys
from pathlib import Path
from typing import Any, Dict, List

from backend.models.database import init_db
from backend.services.localization import get_plain_templates
from backend.services.rag_service import rag_service

logging.basicConfig(level=logging.ERROR)

DISCLAIMER = "Legal information, not legal advice."
MAX_CITATIONS = 5
HEADING_KEYS = ("simple", "meaning", "law", "steps")

PROMPT_LEAKAGE = (
    "Answer in this exact shape",
    "RETRIEVED LEGAL SECTIONS",
    "CONVERSATION SO FAR",
    "USER QUESTION:",
    "SEARCH QUERY (English translation",
    "[Source 1]:",
    "SYSTEM PROMPT",
)

# Short, distinctive part of each language's refusal sentence.
REFUSAL_PHRASES: Dict[str, str] = {
    "en": "do not cover",
    "hi": "कवर नहीं करते",
    "ta": "உள்ளடக்கவில்லை",
    "te": "కవర్ చేయవు",
    "kn": "ಒಳಗೊಂಡಿಲ್ಲ",
    "ml": "ഉൾക്കൊള്ളുന്നില്ല",
    "mr": "उत्तर देत नाहीत",
    "bn": "কভার করে না",
    "gu": "આવરી લેતા નથી",
    "pa": "ਕਵਰ ਨਹੀਂ ਕਰਦੇ",
    "ur": "احاطہ نہیں کرتے",
}


def _norm_section(value: Any) -> str:
    return re.sub(r"\s+", "", str(value or "")).lower()


def _has_leakage(answer: str) -> str:
    lowered = answer.lower()
    for phrase in PROMPT_LEAKAGE:
        if phrase.lower() in lowered:
            return phrase
    return ""


def _act_allowed(act: str, allowed: List[str]) -> bool:
    if not allowed:
        return True
    act_lower = (act or "").lower()
    return any(fragment.lower() in act_lower for fragment in allowed)


def _section_in_answer(answer: str, section: str) -> bool:
    """The renderer prints every cited source as ``[Act, Section]``."""
    return re.search(r",\s*" + re.escape(str(section)) + r"\]", answer) is not None


def _evaluate_grounded(item: Dict[str, Any], answer: str, citations: List[Any]) -> Dict[str, Any]:
    lang = (item.get("language") or "en").lower()
    expected = [str(value) for value in item.get("expected_sections") or []]
    require_all = bool(item.get("require_all"))
    allowed = list(item.get("allowed_acts") or [])
    required_terms = [str(term) for term in item.get("required_terms") or []]

    problems: List[str] = []

    cites = [(c.act, str(c.section), _norm_section(c.section)) for c in citations]
    expected_norm = {_norm_section(value) for value in expected}
    matched: List[str] = []
    for value in expected:
        norm = _norm_section(value)
        if any(sec_norm == norm and _act_allowed(act, allowed) for act, _raw, sec_norm in cites):
            matched.append(value)
    missing = [value for value in expected if value not in matched]
    retrieval_ok = bool(citations) and (
        len(set(matched)) == len(expected_norm) if require_all else bool(matched)
    )

    # Grounding: only the allowed Act families may appear.
    unexpected_acts = [
        f"{act} {section}"
        for act, section, _norm in cites
        if not _act_allowed(act, allowed)
    ]
    if unexpected_acts:
        problems.append("unexpected act: " + ", ".join(unexpected_acts[:3]))
        retrieval_ok = False

    if not citations:
        problems.append("no citations")
    elif len(citations) > MAX_CITATIONS:
        problems.append(f"{len(citations)} citations > {MAX_CITATIONS}")
    if missing:
        problems.append("missing: " + ", ".join(missing))

    # Plain-language headings must be present in the requested language.
    headings = get_plain_templates(lang)
    missing_headings = [key for key in HEADING_KEYS if str(headings[key]) not in answer]
    if missing_headings:
        problems.append("missing headings: " + ", ".join(missing_headings))

    if DISCLAIMER not in answer:
        problems.append("missing disclaimer")

    leaked = _has_leakage(answer)
    if leaked:
        problems.append(f"prompt leakage: {leaked}")

    missing_terms = [term for term in required_terms if term.lower() not in answer.lower()]
    if missing_terms:
        problems.append("missing terms: " + ", ".join(missing_terms))

    unshown = [value for value in matched if not _section_in_answer(answer, value)]
    if unshown:
        problems.append("section label absent: " + ", ".join(unshown))

    answer_ok = retrieval_ok and not problems
    return {
        "retrieval_ok": retrieval_ok,
        "answer_ok": answer_ok,
        "matched": matched,
        "missing": missing,
        "problems": problems,
    }


def _evaluate_refusal(item: Dict[str, Any], answer: str, citations: List[Any]) -> Dict[str, Any]:
    lang = (item.get("language") or "en").lower()
    phrase = REFUSAL_PHRASES.get(lang, REFUSAL_PHRASES["en"])
    problems: List[str] = []

    retrieval_ok = len(citations) == 0
    if citations:
        problems.append("refusal still cited: " + ", ".join(f"{c.act} {c.section}" for c in citations[:3]))
    if phrase.lower() not in answer.lower():
        problems.append(f"missing refusal phrase ({lang})")
    if "14454" not in answer:
        problems.append("missing helpline 14454")
    if DISCLAIMER not in answer:
        problems.append("missing disclaimer")
    leaked = _has_leakage(answer)
    if leaked:
        problems.append(f"prompt leakage: {leaked}")
    if len(answer.strip()) < 30:
        problems.append("refusal answer too short")

    return {
        "retrieval_ok": retrieval_ok,
        "answer_ok": retrieval_ok and not problems,
        "matched": [],
        "missing": [],
        "problems": problems,
    }


def run_evaluation(selected_ids: List[str] | None = None, category: str | None = None) -> int:
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:  # noqa: BLE001
        pass

    init_db()
    test_file = Path(__file__).resolve().parent / "eval_questions.json"
    if not test_file.exists():
        print(f"Error: Eval file not found at {test_file}")
        return 1

    with open(test_file, "r", encoding="utf-8") as handle:
        questions = json.load(handle)

    if category:
        questions = [item for item in questions if item.get("category") == category]
    if selected_ids:
        questions = [
            item for item in questions
            if any(item["id"] == wanted or item["id"].startswith(wanted) for wanted in selected_ids)
        ]
    if not questions:
        print("No benchmark questions matched the selection.")
        return 1

    print("=" * 100)
    print("       NYAYASATHI LEGAL ACCURACY, GROUNDING & PLAIN-LANGUAGE EVALUATION")
    print(f"       Total Benchmark Questions: {len(questions)}")
    print("=" * 100)
    print(f"{'ID':<26} | {'Category':<20} | {'Lang':<4} | {'Retrieval':<9} | {'Answer':<8} | Verdict")
    print("-" * 100)

    retrieval_passed = 0
    answer_passed = 0
    failures: List[str] = []
    results_by_cat: Dict[str, Dict[str, int]] = {}
    results_by_lang: Dict[str, Dict[str, int]] = {}

    for item in questions:
        qid = item["id"]
        cat = item["category"]
        lang = (item.get("language") or "en").lower()
        mode = item.get("mode", "grounded")

        answer, citations = rag_service.answer_query(
            item["question"], requested_language=lang
        )

        if mode == "refuse":
            result = _evaluate_refusal(item, answer, citations)
        else:
            result = _evaluate_grounded(item, answer, citations)

        if result["retrieval_ok"]:
            retrieval_passed += 1
        if result["answer_ok"]:
            answer_passed += 1

        passed = result["answer_ok"]
        if not passed:
            failures.append(qid)

        for bucket, key in ((results_by_cat, cat), (results_by_lang, lang)):
            bucket.setdefault(key, {"total": 0, "passed": 0})
            bucket[key]["total"] += 1
            if passed:
                bucket[key]["passed"] += 1

        if mode == "refuse":
            if passed:
                detail = "refused honestly"
            else:
                detail = "; ".join(result["problems"])
        else:
            if passed:
                detail = "found: " + ", ".join(result["matched"])
            else:
                detail = "; ".join(result["problems"]) or "failed"
        if len(detail) > 74:
            detail = detail[:71] + "..."

        print(
            f"{qid:<26} | {cat:<20} | {lang:<4} | "
            f"{'PASS' if result['retrieval_ok'] else 'FAIL':<9} | "
            f"{'PASS' if result['answer_ok'] else 'FAIL':<8} | {detail}"
        )

    total = len(questions)
    print("=" * 100)
    print(f"RETRIEVAL ACCURACY : {retrieval_passed}/{total} ({retrieval_passed / total * 100:.1f}%)")
    print(f"ANSWER ACCURACY    : {answer_passed}/{total} ({answer_passed / total * 100:.1f}%)")
    print("-" * 100)
    print("By category:")
    for cat, data in sorted(results_by_cat.items()):
        cat_acc = (data["passed"] / data["total"]) * 100.0
        print(f"  {cat:<24}: {data['passed']}/{data['total']} ({cat_acc:.1f}%)")
    print("By language:")
    for lang, data in sorted(results_by_lang.items()):
        lang_acc = (data["passed"] / data["total"]) * 100.0
        print(f"  {lang:<24}: {data['passed']}/{data['total']} ({lang_acc:.1f}%)")
    print("=" * 100)

    if failures:
        print("Failures:", ", ".join(failures))
    return 0 if not failures else 1


def main() -> None:
    parser = argparse.ArgumentParser(description="Run the NyayaSathi legal evaluation benchmark.")
    parser.add_argument(
        "--only",
        help="Comma-separated benchmark IDs or ID prefixes (e.g. traffic-1,criminal-9).",
    )
    parser.add_argument("--category", help="Only run one category.")
    args = parser.parse_args()

    selected = [part.strip() for part in args.only.split(",") if part.strip()] if args.only else None
    sys.exit(run_evaluation(selected_ids=selected, category=args.category))


if __name__ == "__main__":
    main()
