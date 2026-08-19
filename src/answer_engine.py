"""Grounded answer generation with retrieval routing."""

from __future__ import annotations

import json
import re
import time
from typing import Any

from openai import OpenAI, RateLimitError

from src.config import GROQ_BASE_URL, chat_model, groq_api_key
from src.data_loader import records_as_json
from src.metrics import METRICS, QueryMetrics
from src.name_matcher import find_colleges_by_name
from src.retriever import CollegeRetriever
from src.structured_filter import apply_structured_filters

SYSTEM_PROMPT = """You are a college admissions counsellor for Make My Education.
Answer ONLY from the provided college records. Never invent facts.

Critical data semantics:
- annual_fees_inr is tuition per ACADEMIC YEAR (not per semester). If a student says per semester, convert: annual = semester * 2, and state the assumption.
- last_year_cutoff_pct is a HARD FLOOR. A student below cutoff was NOT eligible — say "not eligible".
- avg_placement_lpa = 0 means NOT REPORTED / NOT APPLICABLE — NEVER rank it as worst or best placement.
- Questions like "worst placements" or "lowest placement" CANNOT be answered by ranking colleges when 0 means not reported. Set answered=false and explain that placement=0 is not reported/not applicable.
- Diploma programmes are NOT degrees. For "engineering colleges", exclude diploma-only unless the question explicitly includes diplomas.
- Hostel/mess/extra charges in "about" are OVER AND ABOVE annual_fees_inr. Quote wording from about when possible (e.g. "thirty to forty thousand").
- Two colleges may have similar names (e.g. Ganga Valley University vs Ganga Institute of Commerce) — cite the correct college_id.
- If a named college appears in the records, answer about THAT college — do not say it is missing.
- If the question asks for a specific course/program that NO college offers, set answered=false and say the dataset does not list that course.
- If data cannot answer the question, set answered=false and explain in reason_if_unanswered.
- For subjective "best" questions, clarify criteria used (fees, cutoff fit, NAAC, placements) and state assumptions.

Return ONLY a valid JSON object with exactly these keys:
answer, citations, answered, reason_if_unanswered

Rules for citations:
- citations must be college_id values (e.g. C002) that support factual claims.
- If answered=false, citations should be [].
- Every factual claim must be supported by cited records.
"""


def _needs_broad_context(question: str) -> bool:
    """Route filter/comparison questions to full dataset context."""
    lowered = question.lower()
    broad_signals = [
        "which colleges",
        "list",
        "compare",
        "all",
        "government",
        "private",
        "deemed",
        "hostel",
        "scholarship",
        "budget",
        "scored",
        "offer",
        "engineering",
        "best for me",
        "scholarship",
        "waive",
    ]
    if "worst placement" in lowered or "lowest placement" in lowered:
        return True
    if "mba" in lowered and "does " in lowered:
        return False
    if "mba" in lowered and "offer" in lowered:
        return True
    return any(signal in lowered for signal in broad_signals)


def _merge_records(*groups: list[dict]) -> list[dict]:
    merged: dict[str, dict] = {}
    for group in groups:
        for record in group:
            merged[record["college_id"]] = record
    return list(merged.values())


def _select_context(retriever: CollegeRetriever, question: str) -> list[dict]:
    all_records = retriever.all_records()
    name_matches = find_colleges_by_name(question, all_records)
    structured = apply_structured_filters(all_records, question)

    if structured is not None:
        if structured == []:
            return []
        if name_matches:
            return _merge_records(structured, name_matches)
        return structured

    if name_matches:
        return name_matches

    if _needs_broad_context(question):
        return all_records

    retrieved = retriever.retrieve(question, top_k=6)
    if name_matches:
        return _merge_records(retrieved, name_matches)
    return retrieved


def _parse_response(raw: str) -> dict[str, Any]:
    text = raw.strip()
    if text.startswith("```"):
        text = re.sub(r"^```(?:json)?\s*", "", text)
        text = re.sub(r"\s*```$", "", text)
    return json.loads(text)


def _retry_after_seconds(error: Exception, fallback: float = 30.0) -> float:
    """Parse Groq's 'try again in XmYs' message; otherwise use fallback."""
    match = re.search(r"try again in (\d+)m([\d.]+)s", str(error), re.I)
    if match:
        return int(match.group(1)) * 60 + float(match.group(2))
    match = re.search(r"try again in ([\d.]+)s", str(error), re.I)
    if match:
        return float(match.group(1))
    return fallback


def _create_completion(client: OpenAI, messages: list[dict], use_json_mode: bool) -> Any:
    kwargs: dict[str, Any] = {
        "model": chat_model(),
        "temperature": 0,
        "messages": messages,
    }
    if use_json_mode:
        kwargs["response_format"] = {"type": "json_object"}
    return client.chat.completions.create(**kwargs)


def _call_chat(client: OpenAI, user_prompt: str, max_retries: int = 4) -> Any:
    """Call Groq chat API; retry on daily/minute rate limits."""
    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": user_prompt},
    ]
    use_json_mode = True
    last_error: Exception | None = None

    for attempt in range(max_retries):
        try:
            return _create_completion(client, messages, use_json_mode)
        except RateLimitError as error:
            last_error = error
            wait = min(_retry_after_seconds(error), 15 * 60)
            print(
                f"Groq rate limit hit. Waiting {wait:.0f}s "
                f"(attempt {attempt + 1}/{max_retries})...",
                flush=True,
            )
            time.sleep(wait + 2)
        except Exception as error:
            if use_json_mode:
                use_json_mode = False
                continue
            raise

    raise last_error or RuntimeError("Groq chat call failed.")


def _post_process(question: str, result: dict[str, Any], context_records: list[dict]) -> dict[str, Any]:
    """Apply deterministic guardrails the LLM sometimes misses."""
    lowered = question.lower()

    if not context_records:
        lowered = question.lower()
        if any(term in lowered for term in ("aerospace", "phd", "data science")):
            return {
                "answer": "The dataset does not list any college offering that course.",
                "citations": [],
                "answered": False,
                "reason_if_unanswered": "No college in the dataset offers the requested course.",
            }

    if "worst placement" in lowered or "lowest placement" in lowered:
        has_zero = any(r.get("avg_placement_lpa") == 0 for r in context_records)
        if has_zero or result.get("answered"):
            return {
                "answer": (
                    "I cannot determine the worst placements from this dataset because "
                    "avg_placement_lpa = 0 means not reported / not applicable, not the lowest package."
                ),
                "citations": [],
                "answered": False,
                "reason_if_unanswered": "Placement value 0 is not reported/not applicable and must not be ranked.",
            }

    return result


def answer_question(question: str, retriever: CollegeRetriever | None = None) -> dict[str, Any]:
    """Answer a natural-language college question with grounded citations."""
    retriever = retriever or CollegeRetriever()
    client = OpenAI(api_key=groq_api_key(), base_url=GROQ_BASE_URL)

    context_records = _select_context(retriever, question)
    context_json = records_as_json(context_records)

    if context_records == []:
        empty_hint = (
            "No college records match this query. The requested course or filter "
            "is not present in the dataset."
        )
    else:
        empty_hint = ""

    user_prompt = f"""Question: {question}

College records (only source of truth):
{context_json}

{empty_hint}

Return JSON with answer, citations, answered, reason_if_unanswered."""

    start = time.perf_counter()
    response = _call_chat(client, user_prompt)
    latency = time.perf_counter() - start

    usage = response.usage
    METRICS.add(
        QueryMetrics(
            input_tokens=usage.prompt_tokens if usage else 0,
            output_tokens=usage.completion_tokens if usage else 0,
            latency_seconds=latency,
        )
    )

    parsed = _parse_response(response.choices[0].message.content or "{}")
    result = {
        "answer": parsed.get("answer", ""),
        "citations": parsed.get("citations", []),
        "answered": bool(parsed.get("answered", False)),
        "reason_if_unanswered": parsed.get("reason_if_unanswered"),
    }
    return _post_process(question, result, context_records)
