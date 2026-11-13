"""App-wide settings. Values can be overridden with environment variables
(or a local .env file -- see .env.example)."""

import os

from dotenv import load_dotenv

# Reads a .env file in the project root if one exists (never commit .env!)
load_dotenv()

# Gemini model used for the conversation and for speech-to-text.
# Flash is fast and works on the free tier.
MODEL_NAME = os.environ.get("TUTOR_MODEL", "gemini-3.6-flash")

# How much "thinking" the model does. Lower = faster replies.
THINKING_LEVEL = os.environ.get("TUTOR_THINKING_LEVEL", "low")

# Seconds before a Gemini request gives up instead of hanging.
REQUEST_TIMEOUT_SECONDS = 30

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
