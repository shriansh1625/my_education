"""CLI entry point for grounded college Q&A."""

from __future__ import annotations

from dotenv import load_dotenv

load_dotenv()

import json
import sys

from src.answer_engine import answer_question
from src.config import groq_api_key
from src.retriever import CollegeRetriever


def main() -> None:
    if len(sys.argv) < 2:
        print("Usage: python answer.py \"Your question here\"", file=sys.stderr)
        sys.exit(1)

    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    if not groq_api_key():
        print(
            json.dumps(
                {
                    "answer": "",
                    "citations": [],
                    "answered": False,
                    "reason_if_unanswered": "GROQ_API_KEY is not set.",
                }
            )
        )
        sys.exit(1)

    question = sys.argv[1]
    retriever = CollegeRetriever()
    result = answer_question(question, retriever=retriever)
    print(json.dumps(result, ensure_ascii=False))


if __name__ == "__main__":
    main()
