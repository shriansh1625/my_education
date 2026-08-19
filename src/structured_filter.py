"""Deterministic pre-filtering for structured college queries."""

from __future__ import annotations

import re
from typing import Any

from src.name_matcher import mentions_specific_college

SPECIFIC_COURSE_PATTERNS = [
    r"aerospace",
    r"phd",
    r"physics",
    r"data science",
    r"artificial intelligence",
]


def _parse_budget(question: str) -> dict[str, Any] | None:
    lowered = question.lower()
    per_semester = "semester" in lowered or "per sem" in lowered
    per_year = "per year" in lowered or "/year" in lowered or "year" in lowered

    for match in re.finditer(r"([\d,]+(?:\.\d+)?)\s*(lakh|lac)", lowered):
        value = float(match.group(1).replace(",", "")) * 100_000
        if per_semester and not per_year:
            value *= 2
        return {
            "max_annual_fees_inr": int(value),
            "assumption": "semester→year ×2" if per_semester and not per_year else "annual",
        }

    for match in re.finditer(r"([\d,]+)\s*(?:inr|rupees|rs)?", lowered):
        value = int(match.group(1).replace(",", ""))
        if value > 10_000:
            if per_semester and not per_year:
                value *= 2
            return {
                "max_annual_fees_inr": value,
                "assumption": "semester→year ×2" if per_semester and not per_year else "annual",
            }

    return None


def _parse_score(question: str) -> int | None:
    match = re.search(r"scored?\s*(\d+(?:\.\d+)?)\s*%", question.lower())
    if match:
        return int(float(match.group(1)))
    return None


def _wants_engineering(question: str) -> bool:
    lowered = question.lower()
    return "engineering" in lowered and "diploma" not in lowered


def _wants_mba(question: str) -> bool:
    return "mba" in question.lower()


def _wants_government_hostel(question: str) -> bool:
    lowered = question.lower()
    return "government" in lowered and "hostel" in lowered


def _asks_specific_missing_course(question: str, records: list[dict]) -> bool:
    lowered = question.lower()
    for pattern in SPECIFIC_COURSE_PATTERNS:
        if re.search(pattern, lowered):
            for record in records:
                if re.search(pattern, record["courses_offered"], re.I):
                    return False
                if re.search(pattern, record.get("about", ""), re.I):
                    return False
            return True
    return False


def apply_structured_filters(records: list[dict], question: str) -> list[dict] | None:
    """Return filtered records when question matches a structured pattern."""
    lowered = question.lower()
    filtered = records

    if _asks_specific_missing_course(question, records):
        return []

    if _wants_government_hostel(question):
        return [
            r
            for r in records
            if r["type"] == "Government" and str(r["hostel_available"]).lower() == "yes"
        ]

    if _wants_mba(question) and not mentions_specific_college(question, records):
        return [r for r in records if re.search(r"\bMBA\b", r["courses_offered"], re.I)]

    if _wants_engineering(question):
        filtered = [
            r
            for r in filtered
            if re.search(r"B\.?Tech|B\.?Arch|M\.?Tech", r["courses_offered"], re.I)
            and "diploma" not in r["courses_offered"].lower()
        ]

    score = _parse_score(question)
    if score is not None:
        filtered = [r for r in filtered if r["last_year_cutoff_pct"] <= score]

    budget = _parse_budget(question)
    if budget:
        filtered = [r for r in filtered if r["annual_fees_inr"] <= budget["max_annual_fees_inr"]]

    if "government" in lowered and "private" not in lowered and "deemed" not in lowered:
        if "hostel" not in lowered:
            filtered = [r for r in filtered if r["type"] == "Government"]

    if filtered != records and (
        score is not None or budget or _wants_engineering(question) or _wants_mba(question) or _wants_government_hostel(question)
    ):
        return filtered

    return None
