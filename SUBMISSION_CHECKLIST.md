# Submission Checklist — Deadline: 20 Aug 2026, 11:00 AM

## Before You Submit

- [ ] **Set Groq API key** in `.env` (copy from `.env.example`)
- [ ] Run `python run_all.py` → generates `answers.md` with live outputs
- [ ] Run `python evals/run_evals.py` → note your pass rate in README
- [ ] Run `python measure_costs.py` → update Part D table in README with real numbers
- [x] **Part B** — SynaptiQ ResearchOS in README (GitHub link included)
- [ ] Record **2–3 min demo video** — use `demo/pitch_deck.html` + terminal (see `demo/RECORDING_GUIDE.md`)
- [ ] Push to **GitHub** (public or private with access link)
- [ ] Reply to HR email with:
  - GitHub repo link
  - README (includes Parts B, C, D)
  - Demo video link (Google Drive / Loom / YouTube unlisted)

## Quick Test Commands

```bash
python answer.py "Which colleges offer an MBA, and what do they cost?"
python answer.py "Does Ganga Valley University offer a PhD in Physics?"
python run_all.py
python evals/run_evals.py
python measure_costs.py
```

## Expected Answers (sanity check after running)

| Question | Expected behavior |
|----------|-------------------|
| 78% + ₹1.5L engineering | C003, C009 (not C001 — cutoff 82) |
| MBA colleges | C002 (₹98k), C004 (₹1.75L) |
| Govt + hostel | C007, C012 |
| North Ridge placement | 6.5 LPA (C001) |
| PhD Physics at Ganga Valley | `answered: false` — no PhD offered |
| Low-income scholarships | From `about` field — C002, C005, C007, C012, etc. |
| ₹1L/semester "best" | Convert to ₹2L/year, clarify "best" criteria |

## Interview Prep (they will ask unseen questions)

Be ready to explain:
1. Why you chose ChromaDB + Groq `openai/gpt-oss-120b`
2. How cutoff hard-floor filtering works
3. How you prevent hallucinated fees
4. What your eval failures were and how you'd fix them
5. One live code change (they mentioned this in the assignment)
