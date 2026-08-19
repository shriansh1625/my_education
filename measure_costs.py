"""Measure prototype cost metrics for Part D."""

from __future__ import annotations

import os

from dotenv import load_dotenv

from run_all import PUBLISHED_QUESTIONS
from src.answer_engine import answer_question
from src.config import chat_model, embedding_model
from src.metrics import METRICS
from src.retriever import CollegeRetriever

load_dotenv()

# Groq pricing (USD per 1M tokens) — see https://console.groq.com/docs/models
PRICING = {
    "openai/gpt-oss-120b": {"input": 0.15, "output": 0.60},
    "nomic-embed-text-v1_5": 0.02,
}
USD_TO_INR = 84.0


def main() -> None:
    if not os.environ.get("GROQ_API_KEY"):
        raise SystemExit("GROQ_API_KEY is not set.")

    retriever = CollegeRetriever()

    # One-time embedding estimate: 15 docs, ~250 tokens each
    embedding_tokens_est = 15 * 250

    for question in PUBLISHED_QUESTIONS:
        answer_question(question, retriever=retriever)

    summary = METRICS.summary()
    avg_in = summary["avg_input_tokens"]
    avg_out = summary["avg_output_tokens"]

    chat_pricing = PRICING["openai/gpt-oss-120b"]
    chat_input_cost_usd = (avg_in / 1_000_000) * chat_pricing["input"]
    chat_output_cost_usd = (avg_out / 1_000_000) * chat_pricing["output"]
    per_query_usd = chat_input_cost_usd + chat_output_cost_usd
    per_1k_queries_inr = per_query_usd * 1000 * USD_TO_INR

    embed_cost_inr = 0.0  # local embeddings — no API cost

    print("Part D — Measured Prototype Metrics")
    print("=" * 40)
    print(f"Average input tokens per query:  {avg_in}")
    print(f"Average output tokens per query: {avg_out}")
    print(f"Average end-to-end latency:      {summary['avg_latency_seconds']} s")
    print("Models used (Groq):")
    print(f"  - Embeddings: {embedding_model()}")
    print(f"  - Generation: {chat_model()}")
    print(f"Cost per 1M tokens ({chat_model()}): input $0.15, output $0.60")
    print("Cost per 1M tokens (embeddings):     $0 (local sentence-transformers)")
    print(f"Cost per 1,000 queries (est.):    ₹{per_1k_queries_inr:.2f}")
    print(f"One-time embedding cost (est.):    ₹{embed_cost_inr:.4f}")
    print()
    print("At 50,000 queries/month, cost breaks first (not latency/accuracy on this tiny dataset).")
    print("First change: cache embeddings + frequent-query answers; expect ~40-60% savings.")


if __name__ == "__main__":
    main()
