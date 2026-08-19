# Make My Education — RAG College Counsellor Prototype

A Retrieval-Augmented Generation (RAG) prototype that answers natural-language questions about colleges using **only** the provided `sample_colleges.csv` dataset. Every answer is grounded in data and cites `college_id` values.

## Quick Start

```bash
# 1. Create virtual environment (recommended)
python -m venv .venv
.venv\Scripts\activate        # Windows
# source .venv/bin/activate   # macOS/Linux

# 2. Install dependencies
pip install -r requirements.txt

# 3. Set API key
copy .env.example .env        # Windows
# cp .env.example .env        # macOS/Linux
# Edit .env and set GROQ_API_KEY=gsk-...

# 4. Ask a question
python answer.py "Which colleges offer an MBA, and what do they cost?"
```

### Required interface

```bash
pip install -r requirements.txt
set GROQ_API_KEY=gsk-...      # Windows CMD
# export GROQ_API_KEY=gsk-...  # macOS/Linux
python answer.py "Which colleges offer an MBA, and what do they cost?"
```

**Example output:**

```json
{
  "answer": "Ganga Valley University (₹98,000/yr) and Doon Business School (₹1,75,000/yr).",
  "citations": ["C002", "C004"],
  "answered": true,
  "reason_if_unanswered": null
}
```

## Regenerate Published Answers

```bash
python run_all.py          # writes answers.md
python evals/run_evals.py  # runs custom eval suite
python measure_costs.py    # prints Part D cost metrics
```

---

## Design Choices

### 1. Hybrid retrieval routing

With only 15 colleges, pure semantic search can miss filter-style questions ("list all government colleges with hostel"). The system routes:

- **Broad/filter questions** → full dataset passed to the LLM (still grounded, still cited)
- **Specific lookups** (e.g. placement at one college) → top-6 embedding retrieval via ChromaDB

This balances recall for structured filters with efficiency for point queries.

### 2. One document per college

Each college is embedded as a single rich text block combining structured fields + `about` text. Chunking is unnecessary at this scale; per-college documents preserve citation integrity.

### 3. Strict grounding prompt

The system prompt encodes data-dictionary semantics:

| Rule | Handling |
|------|----------|
| Fees are per **year** | Convert semester → year (×2) and state assumption |
| Cutoff is a **hard floor** | Exclude colleges where student score < cutoff |
| `avg_placement_lpa = 0` | Treated as not reported, not "worst" |
| Diplomas ≠ degrees | Excluded from "engineering college" unless asked |
| Extra charges in `about` | Mentioned when relevant to budget questions |
| Similar names | Disambiguate by `college_id` |

### 4. Model choices (cost-pragmatic)

| Component | Model | Why |
|-----------|-------|-----|
| Embeddings | `onnx-all-MiniLM-L6-v2` (Chroma built-in) | Local ONNX model — no API cost; Groq has no embedding endpoint |
| Generation | `openai/gpt-oss-120b` (Groq) | Strong reasoning via Groq's fast inference |
| Vector store | ChromaDB (local) | Zero infra, runs from clean checkout |

### 5. Refusal over hallucination

When data cannot answer (e.g. PhD in Physics, missing courses), the system returns `answered: false` with a clear reason rather than guessing.

---

## Part B — Proof You've Shipped

**Project:** [SynaptiQ ResearchOS](https://github.com/shriansh1625/synaptiq-researchos) — autonomous multi-agent research intelligence platform (Capgemini Agentify AI Buildathon 2026, Round 2).

| Link | URL |
|------|-----|
| **Live app** | https://synaptiq-researchos.vercel.app/ |
| **API (wake if offline)** | https://synaptiq-api.onrender.com/ |
| **Source code** | https://github.com/shriansh1625/synaptiq-researchos |

*Note: Render free tier sleeps after inactivity. If the app shows "API offline", open the API health URL first, wait ~30–60s, then refresh the Vercel app.*

**What it did:** Goes beyond vanilla RAG for scientific research. A LangGraph pipeline runs five specialized agents — Discovery, Verification, Comparative, Gap Detection, and Executive Brief — to find papers, verify claims at the sentence level, surface contradictions, detect research gaps, and produce a citation-grounded executive brief with an interactive knowledge graph. Includes a benchmark dashboard measuring accuracy, citation precision, and hallucination reduction vs. a 32% vanilla-RAG baseline.

**Who used it:** Built for the Capgemini buildathon judging panel and live demo reviewers (~5 judges + our 5-person team). Deployed as a public web app at [synaptiq-researchos.vercel.app](https://synaptiq-researchos.vercel.app/) so evaluators could run benchmark queries (sub-8s) and full research sessions (3–8 min) without local setup. Also used internally for rehearsal and KPI validation before submission.

**My role:** I owned **all AI-related work** on the project — end to end. That included: LangGraph orchestration and agent routing, all five agents (Discovery, Verification, Comparative, Gap, Brief), hybrid retrieval (FAISS + BM25 + rerank), LLM provider integration and fallback (Gemini → OpenRouter → DeepSeek), prompt templates per agent, the `citation_integrity` post-LLM guardrail (deterministic code that strips unsupported claims from the final brief), benchmark evaluation harness and golden-set KPIs, and AI-side deployment tuning for Render/Vercel.

**What broke in production:**
- **Gemini API 429 rate limits** during live demos — added multi-provider LLM fallback chain and a curated-corpus fast path so demos never return zero papers.
- **Semantic Scholar throttling** — built offline curated corpus fallback when external APIs were slow or down.
- **Render free-tier cold starts** — API sleeps after inactivity; judges saw "API offline" until the Render instance woke up (~30–60s). Mitigated with health-check URL and demo rehearsal flow.
- **Render free-tier memory (512 MB)** — local `torch` embeddings OOM'd on deploy; switched to `EMBEDDING_PROVIDER=gemini` and a slim `requirements-render.txt` so the API boots reliably in production.

**Cost & optimization:** Full "Run Analysis" sessions are expensive (multiple LLM calls across 5 agents). Mitigations: (1) benchmark hero path uses a golden-set fast path under 8s for demos, (2) pre-computed "Load Demo" sessions for instant judge walkthroughs, (3) provider fallback avoids failed retries burning tokens, (4) Redis caching for repeated retrieval. Measured on golden set: citation precision ≥95%, hallucination reduction ≥80% vs. 32% baseline.

---

## Part C — Short Written Reflection

### How would you keep per-query cost low as usage grows?

1. **Cache** frequent queries and pre-computed answers for top 100 college pages
2. **Route** simple filter questions to structured SQL/JSON lookup (no LLM) — only use generation for synthesis
3. **Use smaller models** for retrieval reranking; reserve larger models for complex comparisons
4. **Batch embeddings** offline; never re-embed static college data per query

### How would you stop wrong fees or cutoffs?

1. **Structured validation layer** — after LLM generates answer, programmatically verify every cited fee/cutoff against the database
2. **Template responses** for numeric facts (fees, cutoffs) with LLM only adding narrative context
3. **Confidence gating** — if retrieval score is low, refuse instead of guess
4. **Human review queue** for answers involving financial commitments

### What would you build first at Make My Education?

A **"Can I get in?" eligibility checker** — students enter their percentage, budget, and preferred course; system returns a ranked shortlist with clear cutoff/fee citations. High user value, measurable conversion impact, and naturally grounded in verified data.

### How would you measure whether AI is helping students?

- **Shortlist-to-application conversion rate** (AI users vs. non-AI)
- **Time-to-shortlist** (minutes from first query to 3-college shortlist)
- **Answer accuracy** via weekly human audit on random sample
- **Student satisfaction** (thumbs up/down per answer)
- **Counsellor handoff rate** (fewer unnecessary counsellor calls = AI handled it well)

---

## Part D — Cost, With Numbers

Measured on 18 Aug 2026 via `python measure_costs.py` (7 published questions).

| Metric | Measured value |
|--------|----------------|
| Average input tokens per query | 1,907 |
| Average output tokens per query | 390 |
| Average end-to-end latency per query | 5.6 s |
| Models used | `onnx-all-MiniLM-L6-v2` (local embeddings), `openai/gpt-oss-120b` (Groq chat) |
| Cost per 1M tokens | Input: $0.15, Output: $0.60 (gpt-oss-120b on Groq) |
| Cost per 1,000 queries | ₹43.71 |
| One-time embedding cost | ₹0 (local ONNX via ChromaDB) |

**At 50,000 queries/month:** Cost breaks first (~₹2,185/month at these rates). Latency is acceptable; accuracy depends on eval coverage, not infra. First change: cache frequent-query answers and route simple filter questions through structured lookup without full LLM context — estimated 40–60% cost reduction.

**Eval suite:** 10/10 pass rate (`python evals/run_evals.py`). Initial run was 50%; failures were fixed with name-based retrieval, placement=0 guardrails, and missing-course refusal.

---

## Project Structure

```
├── answer.py              # CLI entry point (required interface)
├── run_all.py             # Regenerates answers.md
├── measure_costs.py       # Part D cost measurements
├── answers.md             # Verbatim outputs for 7 published questions
├── sample_colleges.csv    # Dataset
├── DATA_DICTIONARY.md     # Data semantics (read first!)
├── requirements.txt
├── src/
│   ├── data_loader.py     # CSV loading & document formatting
│   ├── retriever.py       # ChromaDB + local ONNX embeddings
│   ├── answer_engine.py   # Retrieval routing + LLM generation
│   └── metrics.py         # Token/latency tracking
└── evals/
    ├── eval_cases.json    # 10 custom test cases
    └── run_evals.py       # Eval runner with pass rate
```

---

## What I'd Do With More Time

1. **Structured filter engine** — regex/JSON query parser for cutoff, budget, type, hostel filters (no LLM needed)
2. **Answer verification** — post-generation check that every number in the answer matches cited records
3. **Multi-language support** — Hindi/Hinglish query handling for Indian students
4. **Persistent embedding cache** — skip re-embedding on every run
5. **CI eval gate** — block merges if eval pass rate drops below threshold

---

## License

Submission for Make My Education India Pvt. Ltd. hiring process.
