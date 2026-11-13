# Spanish Tutor: Coding Session 1 Recap, Next Steps and Decisions to Review

_Eric, 2026-11-13_

Hi Johnny and Ruben,

I had my first coding session on the tutor today. All the code work is on the branch **`eric/streamlit-voice-app`**; this summary is on `eric/session-1-summary`, which builds on it. Please review and we can merge into `main`.

Start with **`docs/HANDOFF.md`**. It covers the current status, how the code fits together and how to run it.

## ✅ What got done
- **Web app (Streamlit):** a text-message style chat with Lucía. You can type or click the mic and speak. Lucía's replies are read aloud in a Mexican Spanish voice. There's an optional English translation under each reply and a 5-minute session limit.
- **Speech recognition:** Gemini transcribes what you say and is told **not** to fix grammar. Normal speech-to-text tidies up mistakes, which would hide them from the tutor.
- **Tested in the browser:** the mic works end to end, and the transcript keeps learner mistakes. **Our voice-conversation deadline is met.** 🎉
- **Persona:** Lucía is now a barista in **Mexico City** (Coyoacán) instead of Madrid, to match our meeting notes.
- **3 scenarios:** ordering at a café, meeting someone new, and asking for directions.
- **2 correction modes:** guided (hints so the learner fixes it) and direct (answer plus a short reason). Johnny's original prompt is kept as **prompt `v1`**, which is our research baseline.
- **Code structure:** all the tutor logic is in a `tutor/` folder with no UI code in it. The UI (`app.py`) is deliberately plain, so whoever does the frontend can restyle or rebuild it without touching the tutor logic. Johnny's `tutor.py` is replaced by `cli.py` for quick testing in the terminal.
- **Research evaluation:** `eval/` runs our test sentences through the tutor 3 times each and exports a spreadsheet for us to score. A second script then calculates trigger rate, sycophancy rate, false corrections and the other metrics from our research plan. Instructions are in `docs/RESEARCH_EVAL.md`.
- **Saved conversations:** each conversation is saved as a file, as groundwork for the stats page.
- **Tests, setup and hosting docs:** automated tests that run without an API key, a README with setup steps, and hosting instructions (`docs/DEPLOYMENT.md`).
- **Fixed timeouts:** Gemini's Flash models were overloaded and kept timing out. The app now uses a faster model and switches to a backup model automatically if one is busy. Replies went from 15–30 seconds to about 2 seconds.

## ⚠️ Action needed: the API key
The Gemini key was in `tutor.py` on GitHub, and it's still visible in the commit history. **Johnny, please make a new key in Google AI Studio and delete the old one.** From now on, each of us puts our own key in a local `.env` file, which git ignores. Instructions are in the README.

## 🔜 Next steps

**This week:**
1. Review and merge the branch.
2. Replace the API key (above).

**Research track (the most important part):**

3. **Ruben:** collect real beginner mistakes from the teachers for `eval/test_cases.json`, plus some correct sentences as controls. The current examples are placeholders I wrote.
4. Run the **v1 baseline** in both modes and split up the scoring.
5. Write **prompt v2** based on the failures, then re-run. Early tests already show two problems to fix:
   - Lucía sometimes says "¡Muy bien!" to a wrong sentence (exactly the sycophancy we're studying).
   - Guided hints sometimes give the answer away ("¿un pan o una pan?").

**Frontend track (can happen at the same time):**

6. Sketch the screens and decide whether to keep Streamlit or build a custom frontend.
7. Build the pages from our notes:
   - landing page and login
   - new or continue conversation, and a scenario picker
   - stats page after a session
   - review of past conversations

**Backend:**

8. Have the AI tag each learner turn as error or no error, with the error type. The stats page needs this, and it could also speed up our scoring.
9. Add user accounts and a free hosted database (e.g. Supabase). Saved conversations are local files right now, and Render's free hosting wipes them on every redeploy and restart.
10. Deploy to Render and connect Ruben's domain.

## 🔧 Decisions I made that we can change
I made these so I could keep moving. Any of them can be revisited:

| Decision | What I chose | Why | How easy to change |
|---|---|---|---|
| **AI model** | `gemini-3.5-flash-lite`, with automatic backups | The bigger Flash models were overloaded (timeouts, 15–30 s replies). Flash-lite replies in about 2 s | One setting. **We need to pick one fixed model for the research runs.** Flash-lite is fast but smaller |
| **UI framework** | Streamlit | It was already in our notes, the whole UI is Python, it has a built-in chat and mic, and the API key stays on the server | Easy. Only `app.py` would be replaced (e.g. FastAPI plus a custom HTML/JS frontend). See `docs/TECH_CHOICES.md` |
| **Hosting** | Render (free), with Ruben's domain pointed at it from Bluehost | Bluehost's shared hosting can't run a Python app like this. A Bluehost VPS could, but it costs money and needs server upkeep | Easy |
| **Persona** | Lucía Hernández, 26, barista at "Café La Jacaranda" in Coyoacán | Our notes said one Mexican persona with a clear accent | Easy. Edit `tutor/persona.py` |
| **Voice** | gTTS, Mexican accent, female voice | Free and simple | Medium. A male voice needs a different service (Gemini or Google Cloud TTS) |
| **Scenarios** | Café, meeting someone, directions | Our notes said to pick 2–3 at level 1 | Easy. Edit `tutor/scenarios.py` |
| **Speech recognition** | Gemini (rather than running Whisper locally) | Free, no extra installs, works once deployed, and it passed the browser test | Medium |
| **Where feedback appears** | Lucía corrects **in character** | Simplest to build first | Medium. A separate tutor panel is one of our research questions |
| **Correction style** | Learner picks guided or direct in the sidebar | Matches the two modes in the prompt | Easy to hide or fix the mode for the study |
| **Session length** | 5-minute limit | From our notes | One setting |
| **Prompt versions** | Johnny's prompt is frozen as `v1` (baseline). New ideas go in `v2`, `v3`, … | Keeps the comparison between prompt versions fair | This is how the method works, so let's keep it |
| **False-correction rate** | Divided by the correct (control) sentences | Our project doc divides by error turns, which I think is a typo | Need the team to confirm |
| **Saved eval results** | Real eval results are committed to GitHub. Saved conversations are not | Results are research data. Conversations could contain people's speech | Easy |

Questions or disagreements are welcome, especially on the model choice and the false-correction formula. Those two affect the research.

Eric
