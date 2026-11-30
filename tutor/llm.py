"""Thin wrapper around the Gemini API (google-genai SDK).

Everything that talks to Gemini lives here, so swapping to another model
provider only means changing this file.

Reliability: Gemini sometimes returns 503 "high demand", 500, or 504
DEADLINE_EXCEEDED, especially the bigger Flash models. When that happens the
app automatically tries the next model in config.FALLBACK_MODELS. The eval
harness passes allow_fallback=False so research results come from one model.
"""

import logging
from dataclasses import dataclass

from google import genai
from google.genai import errors, types

from . import config

log = logging.getLogger(__name__)
_client = None

# Errors worth retrying with another model: rate limit, server errors, timeouts.
TRANSIENT_STATUS_CODES = {429, 500, 502, 503, 504}


class MissingApiKeyError(RuntimeError):
    pass


class ModelBusyError(RuntimeError):
    """Every model we tried was overloaded or timed out."""


@dataclass
class LLMReply:
    text: str
    model: str  # which model actually answered (may be a fallback)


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


def is_transient(error: Exception) -> bool:
    if isinstance(error, errors.APIError):
        return error.code in TRANSIENT_STATUS_CODES
    if isinstance(error, (TimeoutError, ConnectionError)):
        return True
    # The SDK's HTTP library has its own timeout/network exception classes;
    # match them by name so we don't depend on which library it uses.
    names = [cls.__name__ for cls in type(error).__mro__]
    return any("Timeout" in n or n in ("NetworkError", "ConnectError", "ReadError") for n in names)


def _models_to_try(model: str | None, allow_fallback: bool) -> list[str]:
    models = [model or config.MODEL_NAME]
    if allow_fallback:
        models += [m for m in config.FALLBACK_MODELS if m not in models]
    return models


def _with_fallback(request, model: str | None, allow_fallback: bool) -> LLMReply:
    """Run request(model_name) -> text, moving down the model list on
    transient errors. Non-transient errors (bad key, bad request) raise at once."""
    last_error = None
    for name in _models_to_try(model, allow_fallback):
        try:
            return LLMReply(text=request(name), model=name)
        except Exception as e:
            if not is_transient(e):
                raise
            log.warning("Model %s failed (%s); trying next model", name, e)
            last_error = e
    raise ModelBusyError(
        "Gemini is overloaded right now (tried: "
        + ", ".join(_models_to_try(model, allow_fallback))
        + f"). Last error: {last_error}"
    ) from last_error


def _to_contents(history: list[dict]) -> list[types.Content]:
    """Convert our history format [{'role': 'user'|'model', 'text': ...}]
    into Gemini's Content objects."""
    return [
        types.Content(role=turn["role"], parts=[types.Part.from_text(text=turn["text"])])
        for turn in history
    ]


def generate_reply(
    system_prompt: str, history: list[dict], model: str | None = None, allow_fallback: bool = True
) -> LLMReply:
    """Send the whole conversation so far and return the tutor's reply.

    We keep the history ourselves (instead of using client.chats) so it can
    be saved, replayed by the eval harness, and survive Streamlit reruns.
    """
    contents = _to_contents(history)
    gen_config = types.GenerateContentConfig(
        system_instruction=system_prompt,
        thinking_config=types.ThinkingConfig(thinking_level=config.THINKING_LEVEL),
    )

    def request(name: str) -> str:
        response = get_client().models.generate_content(model=name, contents=contents, config=gen_config)
        return (response.text or "").strip()

    return _with_fallback(request, model, allow_fallback)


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


def transcribe_audio(
    audio_bytes: bytes, mime_type: str = "audio/wav", model: str | None = None, allow_fallback: bool = True
) -> str:
    """Speech-to-text (ASR) using Gemini's audio understanding."""
    contents = [types.Part.from_bytes(data=audio_bytes, mime_type=mime_type), TRANSCRIBE_PROMPT]
    gen_config = types.GenerateContentConfig(
        temperature=0,
        thinking_config=types.ThinkingConfig(thinking_level=config.THINKING_LEVEL),
    )

    def request(name: str) -> str:
        response = get_client().models.generate_content(model=name, contents=contents, config=gen_config)
        return (response.text or "").strip()

    return _with_fallback(request, model, allow_fallback).text
