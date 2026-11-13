"""App-wide settings. Values can be overridden with environment variables
(or a local .env file -- see .env.example)."""

import os

from dotenv import load_dotenv

# Reads a .env file in the project root if one exists (never commit .env!)
load_dotenv()

# Gemini model used for the conversation and for speech-to-text.
# 2026-11-13: flash-lite answered in ~2 s, while the bigger Flash models were
# often overloaded (503/504 errors, 15-30 s replies). See docs/HANDOFF.md.
MODEL_NAME = os.environ.get("TUTOR_MODEL", "gemini-3.5-flash-lite")

# If the main model is overloaded or times out, the APP tries these in order.
# The eval harness never falls back (results must come from one model).
FALLBACK_MODELS = [
    m.strip()
    for m in os.environ.get("TUTOR_FALLBACK_MODELS", "gemini-3.1-flash-lite,gemini-3.6-flash").split(",")
    if m.strip()
]

# How much "thinking" the model does. Lower = faster replies.
THINKING_LEVEL = os.environ.get("TUTOR_THINKING_LEVEL", "low")

# Seconds before ONE Gemini request gives up (then the next fallback model is
# tried). Gemini also enforces this server-side, returning 504 DEADLINE_EXCEEDED.
REQUEST_TIMEOUT_SECONDS = int(os.environ.get("TUTOR_REQUEST_TIMEOUT_SECONDS", 20))

# Meeting notes: sessions are capped at 5 minutes.
SESSION_LIMIT_SECONDS = int(os.environ.get("TUTOR_SESSION_LIMIT_SECONDS", 5 * 60))

# Which prompt version the app uses (see tutor/prompts.py).
DEFAULT_PROMPT_VERSION = os.environ.get("TUTOR_PROMPT_VERSION", "v1")

# Voice output: gTTS with Mexican Spanish accent (Google's .com.mx domain).
TTS_LANG = "es"
TTS_TLD = "com.mx"

# Where finished conversations are saved as JSON (git-ignored).
SESSION_LOG_DIR = os.environ.get("TUTOR_SESSION_LOG_DIR", "data/sessions")


def get_api_key() -> str | None:
    """Return the Gemini API key, or None if it isn't set."""
    return os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY")
