"""Run custom evaluation suite and print pass rate."""

from __future__ import annotations

import json
import os
import re
import sys
import time
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src.answer_engine import answer_question
from src.retriever import CollegeRetriever

load_dotenv(ROOT / ".env")

EVAL_CASES_PATH = Path(__file__).resolve().parent / "eval_cases.json"


def _normalize(text: str) -> str:
    return re.sub(r"\s+", " ", text.lower()).strip()


def _check_citations(citations: list[str], expected_ids: list[str]) -> bool:
    return set(expected_ids).issubset(set(citations))


def _check_contains_any(text: str, expected_substrings: list[str]) -> bool:
    """Pass if ALL substrings appear in text (case-insensitive)."""
    normalized = _normalize(text)
    return all(sub.lower() in normalized for sub in expected_substrings)


def _check_contains(answer: str, expected_substrings: list[str]) -> bool:
    return _check_contains_any(answer, expected_substrings)


def _check_contains_any_one(text: str, options: list[str]) -> bool:
    """Pass if ANY option appears in text (case-insensitive)."""
    normalized = _normalize(text)
    return any(option.lower() in normalized for option in options)


def evaluate_case(case: dict, retriever: CollegeRetriever) -> dict:
    result = answer_question(case["question"], retriever=retriever)
    checks = []

    if "expect_answered" in case:
        checks.append(result["answered"] == case["expect_answered"])

    combined_text = f"{result.get('answer', '')} {result.get('reason_if_unanswered') or ''}"

    if case.get("must_mention"):
        checks.append(_check_contains_any(combined_text, case["must_mention"]))

    if case.get("must_mention_any"):
        checks.append(_check_contains_any_one(combined_text, case["must_mention_any"]))

    if case.get("must_mention_groups"):
        checks.append(
            all(
                _check_contains_any_one(combined_text, group)
                for group in case["must_mention_groups"]
            )
        )

    if case.get("must_not_mention"):
        checks.append(
            all(sub.lower() not in _normalize(result["answer"]) for sub in case["must_not_mention"])
        )

    if case.get("must_cite"):
        checks.append(_check_citations(result["citations"], case["must_cite"]))

    passed = all(checks) if checks else result["answered"]
    return {"id": case["id"], "passed": passed, "result": result}


def main() -> None:
    if not os.environ.get("GROQ_API_KEY"):
        raise SystemExit("GROQ_API_KEY is not set.")

    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    cases = json.loads(EVAL_CASES_PATH.read_text(encoding="utf-8"))
    retriever = CollegeRetriever()

    outcomes = []
    for index, case in enumerate(cases):
        if index:
            time.sleep(2)
        outcomes.append(evaluate_case(case, retriever))
    passed = sum(1 for outcome in outcomes if outcome["passed"])
    total = len(outcomes)
    pass_rate = round((passed / total) * 100, 1) if total else 0.0

    print(f"Eval pass rate: {passed}/{total} ({pass_rate}%)")
    print()
    for outcome in outcomes:
        status = "PASS" if outcome["passed"] else "FAIL"
        print(f"[{status}] {outcome['id']}")
        if not outcome["passed"]:
            print(json.dumps(outcome["result"], ensure_ascii=False, indent=2))
            print()


if __name__ == "__main__":
    main()
