# Tech Choices: Streamlit, Bluehost, and Hosting

_Written 2026-11-13 (Eric, coding session 1). Revisit this when the frontend work starts._

## Streamlit and Bluehost do different jobs

They are not alternatives to each other:

- **Streamlit** is a Python library for building the web page (chat bubbles, mic button, sidebar). It's the **code** for the UI.
- **Bluehost** is a **place** that hosts websites. Render and Streamlit Community Cloud are also hosts.

So there are two separate questions: **which framework builds the UI**, and **where it is hosted**.

## Why Streamlit for the UI (for now)

- **The team already chose it.** Meeting notes: "Streamlite/on render, Bluehost", and the group decided to stay Python-based.
- **It's fast to build.** It comes with a chat window and mic recording, so the whole UI (`app.py`) is about 100 lines of Python with no HTML, CSS or JavaScript. That mattered for the week-of-11/15 deadline (a working voice conversation).
- **It keeps the API key safe.** The Gemini key stays on the server. A plain HTML page calling Gemini from the browser would expose the key to every visitor.

**The downside:** Streamlit gives you limited control over how things look. A fully custom design will hit its limits.

**Ways out if we outgrow it:** a small Python backend (FastAPI or Flask) with a
custom HTML/CSS/JavaScript frontend. The code is already set up for this. All the
tutor logic lives in `tutor/` and doesn't depend on Streamlit, so only `app.py`
would be replaced. The frontend would call endpoints that wrap `TutorSession`
(`send_text`, `send_audio`, ...). See "Frontend" in `docs/HANDOFF.md`.

## Why not host on Bluehost

Whatever UI framework we use, the app needs a **Python program running
constantly** to call Gemini. Bluehost's standard shared plans are built for PHP
sites like WordPress and aren't designed for that. A Bluehost VPS could do it, but
it costs extra and someone has to set up and maintain a Linux server.

**What Bluehost is still useful for:** the domain `linguainteractive.com`.
- Host the app free on Render and point `app.linguainteractive.com` at it from Bluehost's DNS settings (steps in `docs/DEPLOYMENT.md`).
- If we switch to a custom frontend later, the static HTML/CSS/JS part could live on Bluehost. The Python backend would still need to run somewhere like Render.

## Recommendation

1. **Keep Streamlit for now** to hit the voice-conversation deadline and start the evaluation runs. The research evaluation (`eval/`) doesn't use the UI at all.
2. **Let the frontend developer decide** whether Streamlit's look is good enough, or whether to build a custom frontend on top of `tutor/`.
3. **Host on Render (free)** and use Bluehost only for the domain.
