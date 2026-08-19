# Demo Video Recording Guide (Muted, 2–3 min)

## Open the pitch deck

1. Double-click `demo/pitch_deck.html` (opens in browser)
2. Press **F11** for fullscreen
3. Use **→** arrow or **click right side** to advance slides

---

## Recording flow (recommended)

| Time | Slide | Action |
|------|-------|--------|
| 0:00–0:25 | 1–2 | Title + Problem (advance with →) |
| 0:25–0:50 | 3–4 | Architecture + Grounding rules |
| 0:50–1:20 | **5** | **Switch to terminal** — run MBA question, pause on JSON |
| 1:20–1:50 | **6** | Run PhD Physics question, pause on `answered: false` |
| 1:50–2:15 | 7 | Eval slide — optionally run `python evals/run_evals.py` in terminal |
| 2:15–2:30 | 8–10 | Cost metrics → SynaptiQ → Thank you |

**Total: ~2 min 30 sec**

---

## Terminal commands (copy before recording)

```bash
cd c:\Users\shria\Desktop\my_education

python answer.py "Which colleges offer an MBA, and what do they cost?"

python answer.py "Does Ganga Valley University offer a PhD in Physics?"
```

---

## Before you record

- [ ] Update GitHub URL on **slide 10** in `pitch_deck.html`
- [ ] Test both `answer.py` commands (Groq key working)
- [ ] Zoom terminal font to 16–18
- [ ] Close extra tabs/notifications

---

## Recording tools (Windows)

- **Win + G** → Screen recording
- **OBS Studio** (free)
- **Loom** (easy upload link)

Upload to Google Drive / YouTube (unlisted) and attach link in HR email.
