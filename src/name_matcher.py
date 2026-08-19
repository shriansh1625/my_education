"""Match college records when a question names a specific institution."""

from __future__ import annotations

import re

STOPWORDS = {
    "college",
    "institute",
    "university",
    "school",
    "national",
    "government",
    "private",
    "the",
    "and",
    "of",
}


def _name_tokens(name: str) -> set[str]:
    tokens = {t for t in re.split(r"\W+", name.lower()) if len(t) > 2}
    return tokens - STOPWORDS


def find_colleges_by_name(question: str, records: list[dict]) -> list[dict]:
    """Return colleges whose name tokens overlap strongly with the question."""
    question_lower = question.lower()
    matches: list[dict] = []

    for record in records:
        name = record["name"]
        name_lower = name.lower()

        if name_lower in question_lower:
            matches.append(record)
            continue

        tokens = _name_tokens(name)
        if not tokens:
            continue

        overlap = sum(1 for token in tokens if token in question_lower)
        # Require at least 2 distinctive tokens, or 1 if only one exists.
        needed = min(2, len(tokens))
        if overlap >= needed:
            matches.append(record)

    return matches


def mentions_specific_college(question: str, records: list[dict]) -> bool:
    return bool(find_colleges_by_name(question, records))
