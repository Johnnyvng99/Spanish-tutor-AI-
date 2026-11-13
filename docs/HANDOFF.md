# Developer Handoff

_Last updated: 2026-11-13 (Eric, coding session 1)_

## Where things stand

Done in session 1 (branch `eric/streamlit-voice-app`):

- [x] Restructured Johnny's `tutor.py` prototype into a `tutor/` package with no UI code in it
- [x] **Persona moved to Mexico City** (meeting notes: one persona, Mexican Spanish). Lucía Hernández, barista at Café La Jacaranda in Coyoacán
- [x] **3 scenarios** at skill level 1: ordering at a café, meeting someone new, asking for directions
- [x] **Guided / direct correction modes** (Johnny's rules, now prompt version `v1` = research baseline)
- [x] **Streamlit web app**: text-message style transcript, typing **or** mic in the same input box, English translation toggle, 5-minute session cap
- [x] **ASR (speech to text)** via Gemini, with a prompt that tells it **not** to fix the learner's grammar (normal ASR "cleans up" mistakes, which would hide them from the tutor)
- [x] **Voice replies** via gTTS with a Mexican accent (`tld="com.mx"`)
- [x] Conversations saved as JSON in `data/sessions/` (groundwork for the stats/review pages)
- [x] **Evaluation harness** for the research method (`eval/`), see `docs/RESEARCH_EVAL.md`
- [x] Offline tests (`python -m pytest`), Render deploy config, these docs
- [x] Removed the hard-coded API key from the code (keys now go in `.env`, which is git-ignored)

**Live smoke test (2026-11-13, `gemini-3.6-flash`, prompt v1):** chat works in both
modes, and ASR kept the learner's errors ("Yo es de Boston y yo querer un café." came back
verbatim). Early observations for the eval (one run each, not data yet):
- Both modes opened an error turn with **"¡Muy bien!"**. That's the sycophancy pattern we're studying, and a likely target for prompt v2.
- Guided mode offered "¿una pan o un pan?" as a choice, which arguably gives the answer away.
- Direct mode asked two questions in one reply, and one reply took 23 s (another took 2.5 s). Watch latency.
- Replies sometimes use Markdown `**bold**`. The app renders it fine.

**Model change (same day):** in the first real app test, the reply failed with
`504 DEADLINE_EXCEEDED`. In testing, the Flash models (`gemini-3.6/3.7/3.8-flash`)
were often overloaded (503 "high demand", 500, 504) and took 15-30 s when they did answer.
- The default model is now **`gemini-3.5-flash-lite`**: about 1.5-2 s per reply, and it keeps learner errors in ASR.
- If a model returns 429/500/503/504 or times out (20 s), the **app** automatically tries `config.FALLBACK_MODELS`. If all of them fail, the app shows a "servers are busy, send again" message.
- The **eval harness never falls back** (`--model` picks one), and each reply records the model that wrote it.
- 🔶 **Team decision:** which model should be used for the research runs? Flash-lite is fast but is a smaller model (one guided reply gave the answer away). Flash may give better feedback when it isn't overloaded. Either way, keep the model fixed across prompt versions.

**Browser mic test (2026-11-13, Eric):** ✅ recording in the browser works end to end, and
the transcript keeps the learner's errors. The week-of-11/15 goal (working voice
conversation for 1 scenario) is met.

## How the code fits together

```
app.py / cli.py / eval/run_eval.py      <- frontends (only call TutorSession)
            │
     tutor/session.py   TutorSession: messages, send_text(), send_audio(), timer, save()
       │        │
 prompts.py   llm.py (Gemini: generate_reply, transcribe_audio)   speech.py (gTTS, split_reply)
 persona.py
 scenarios.py
```

- `TutorSession` keeps the conversation history itself and sends the full history every turn. This lets the eval harness replay scripted conversations, lets Streamlit survive reruns, and makes saving easy.
- Gemini needs the first turn to come from the user, so `model_history()` puts a placeholder user turn before Lucía's scripted greeting.
- To switch to another model provider later, only `tutor/llm.py` changes.

## Frontend (for whoever takes the UI)

`app.py` is **intentionally bare**: plain Streamlit chat bubbles, a sidebar for settings, and nothing custom. Restyle it or replace it as you like. For example, you could swap it for FastAPI plus a custom HTML/JS frontend; see `docs/TECH_CHOICES.md` for the tradeoffs. The contract is:

```python
from tutor.session import TutorSession
s = TutorSession(scenario_id="ordering_coffee", mode="guided", show_english=True)
s.messages                         # list[Message]; Message has role, text, spanish, english, source
s.send_text("Quiero una pan")      # -> tutor Message
s.send_audio(wav_bytes, "audio/wav")   # -> (learner Message, tutor Message or None if inaudible)
s.seconds_left, s.is_over          # 5-minute cap
s.save()                           # JSON to data/sessions/
from tutor.speech import text_to_speech   # Spanish text -> MP3 bytes
from tutor.scenarios import SCENARIOS     # id -> title, goals, ...
```

UI items from the meeting notes that are still open:
- Landing page: login, continue/new conversation, pick topic/scenario/partner, vocab practice, review past conversations
- Stats page after a session: what went well, mistakes, common-mistake highlights. Saved JSON has the raw transcript, but corrections aren't tagged yet (see next steps)
- Sketch of the during-conversation layout (research question: feedback **in character** vs a separate **tutor panel**)

## Suggested next steps (rough priority)

1. **Rotate the old Gemini key.** It was committed in `tutor.py` and is still in git history. Revoke it in Google AI Studio.
2. ~~Live test with a real key~~ Done 2026-11-13: chat, ASR and browser mic all work (see top of this file).
3. **Real test cases**: replace the placeholder cases in `eval/test_cases.json` with the teachers' beginner sentences (Ruben). Then run the v1 baseline (3 runs per case, both modes) and score it.
4. **Prompt v2+**: write it based on the baseline's failure categories (add to `PROMPT_VERSIONS` in `tutor/prompts.py`, and never edit v1).
5. **Structured feedback for stats**: e.g. a second cheap Gemini call per turn (or a JSON response) that tags `{error: bool, category, corrected}`. That powers the stats page and could automate part of the eval scoring.
6. User accounts + persistent storage. Render's free disk is wiped on every deploy and restart, so `data/sessions/` won't persist there. Use a free hosted DB (e.g. Supabase or Firebase) when the login/stats pages are built.
7. Deploy (see `docs/DEPLOYMENT.md`).

## Open questions for the team

- Male or female voice? gTTS has one voice per accent. If we want to pick a gender, we'd need Gemini TTS or Google Cloud TTS.
- Feedback placement: in character (current) or a separate tutor panel?
- Learner-chosen correction level ("gentle" / "push me") maps onto guided/direct. Should the learner see that toggle, or should it be fixed for the study?
- Are the 3 scenarios right? (The notes said to pick 2-3, adjusted after interviews.)

## Gotchas

- Browsers only allow mic access on `https://` or `localhost`. Render and Streamlit Cloud both give you HTTPS.
- Free tier Gemini has rate limits. `eval/run_eval.py` waits 4 seconds between calls by default (`--delay`).
- gTTS needs internet access (it uses Google Translate's voice). If it fails, the app still works without audio.
- On Windows, if `python` opens the Microsoft Store, use `py` or the venv's python.
