# Spanish Tutor AI (CS5340 Human/AI Interaction, The CHI Translators)

A conversation partner for novice Spanish learners. **Lucía**, a barista in
Mexico City, chats with you in simple Spanish. She avoids sycophancy and uses
research-backed corrective feedback: in *guided* mode she gives hints so you can
fix your own mistakes, and in *direct* mode she gives the correct form and a short reason.

You can type or speak. Speech is transcribed by Gemini, and Lucía's replies are
read aloud with a Mexican Spanish voice.

**New to the project? Read [`docs/HANDOFF.md`](docs/HANDOFF.md) first.** Session 1 recap: [`docs/SESSION_1_SUMMARY.md`](docs/SESSION_1_SUMMARY.md).
Why Streamlit and not Bluehost? See [`docs/TECH_CHOICES.md`](docs/TECH_CHOICES.md).

## Quick start (Windows / PowerShell)

```powershell
py -3.12 -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy .env.example .env        # then paste your Gemini key into .env
streamlit run app.py          # opens http://localhost:8501
```

macOS/Linux: `python3 -m venv venv && source venv/bin/activate`, the rest is the same.

Free Gemini key: https://aistudio.google.com/apikey. Each person should use their own key, in `.env` only.

## Other commands

| Command | What it does |
|---|---|
| `python cli.py` | Terminal chat (fast prompt testing). `--help` for options |
| `python -m pytest` | Offline tests (no key needed) |
| `python -m eval.run_eval --dry-run` | Check the eval pipeline without API calls |
| `python -m eval.run_eval --prompt-version v1 --mode guided` | Real scripted evaluation, see `docs/RESEARCH_EVAL.md` |
| `python -m eval.summarize eval/results/<file>.csv` | Compute metrics from scored results |

## Project layout

```
app.py              Streamlit UI (kept simple on purpose, only layout)
cli.py              Terminal version
tutor/              All tutor logic, no UI code
  session.py        TutorSession: the API every frontend uses
  prompts.py        Versioned system prompts (v1 = baseline)
  persona.py        Lucía's background
  scenarios.py      Ordering at a café / Meeting someone / Asking directions
  llm.py            Gemini calls (chat + speech-to-text)
  speech.py         Text-to-speech (gTTS) + reply parsing
  config.py         Settings (model name, 5-min limit, ...)
eval/               Research evaluation harness + test cases
tests/              Offline unit tests
docs/               Handoff notes, research eval guide, deployment
render.yaml         Free hosting on Render
```
