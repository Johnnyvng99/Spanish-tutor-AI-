"""Thin wrapper around the Gemini API (google-genai SDK).

Everything that talks to Gemini lives here, so swapping to another model
provider only means changing this file.
"""

from google import genai
from google.genai import types

from . import config

_client = None


class MissingApiKeyError(RuntimeError):
    pass


def get_client() -> genai.Client:
    """Create the Gemini client once and reuse it."""
    global _client
    if _client is None:
        key = config.get_api_key()
        if not key:
            raise MissingApiKeyError(
                "No Gemini API key found. Copy .env.example to .env and set "
                "GEMINI_API_KEY (get a free key at https://aistudio.google.com/apikey)."
            )
        _client = genai.Client(
            api_key=key,
            http_options=types.HttpOptions(timeout=config.REQUEST_TIMEOUT_SECONDS * 1000),
        )
    return _client


def _to_contents(history: list[dict]) -> list[types.Content]:
    """Convert our history format [{'role': 'user'|'model', 'text': ...}]
    into Gemini's Content objects."""
    return [
        types.Content(role=turn["role"], parts=[types.Part.from_text(text=turn["text"])])
        for turn in history
    ]


def generate_reply(system_prompt: str, history: list[dict], model: str | None = None) -> str:
    """Send the whole conversation so far and return the tutor's reply text.

    We keep the history ourselves (instead of using client.chats) so it can
    be saved, replayed by the eval harness, and survive Streamlit reruns.
    """
    response = get_client().models.generate_content(
        model=model or config.MODEL_NAME,
        contents=_to_contents(history),
        config=types.GenerateContentConfig(
            system_instruction=system_prompt,
            thinking_config=types.ThinkingConfig(thinking_level=config.THINKING_LEVEL),
        ),
    )
    return (response.text or "").strip()


# The transcription prompt matters a lot for THIS project: a normal ASR
# system "cleans up" speech, which would silently fix the learner's grammar
# mistakes before the tutor ever sees them. We need the errors kept.
TRANSCRIBE_PROMPT = (
    "Transcribe this audio of a beginner Spanish learner EXACTLY as spoken. "
    "Do NOT correct grammar, gender, verb conjugations or word choice; keep "
    "every mistake. Keep any English words they use. Add normal punctuation "
    "only. If the audio is silent or unintelligible, return exactly: [inaudible]. "
    "Return only the transcript, nothing else."
)


def transcribe_audio(audio_bytes: bytes, mime_type: str = "audio/wav", model: str | None = None) -> str:
    """Speech-to-text (ASR) using Gemini's audio understanding."""
    response = get_client().models.generate_content(
        model=model or config.MODEL_NAME,
        contents=[
            types.Part.from_bytes(data=audio_bytes, mime_type=mime_type),
            TRANSCRIBE_PROMPT,
        ],
        config=types.GenerateContentConfig(
            temperature=0,
            thinking_config=types.ThinkingConfig(thinking_level=config.THINKING_LEVEL),
        ),
    )
    return (response.text or "").strip()
