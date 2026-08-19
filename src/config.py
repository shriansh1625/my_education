"""Shared Groq API configuration."""

from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv

# Load .env before reading any variables (import order safe).
load_dotenv(Path(__file__).resolve().parent.parent / ".env")

GROQ_BASE_URL = "https://api.groq.com/openai/v1"


def groq_api_key() -> str:
    return os.environ.get("GROQ_API_KEY", "").strip()


def chat_model() -> str:
    return os.environ.get("GROQ_CHAT_MODEL", "openai/gpt-oss-120b").strip()


def embedding_model() -> str:
    return "onnx-all-MiniLM-L6-v2"
