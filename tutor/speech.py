"""Voice input/output helpers.

- ASR (speech -> text): Gemini, see llm.transcribe_audio
- TTS (text -> speech): gTTS (free, Mexican accent via tld="com.mx")
"""

import io
import re

from gtts import gTTS

from . import config
from .llm import transcribe_audio

__all__ = ["transcribe_audio", "split_reply", "text_to_speech"]

# A line that is entirely wrapped in parentheses, e.g. "(Hi! How are you?)"
_TRANSLATION_LINE = re.compile(r"^\s*\((.+)\)\s*$")


def split_reply(reply: str) -> tuple[str, str]:
    """Split a tutor reply into (spanish, english).

    With translations on, the prompt asks for Spanish first, then the English
    translation on its own line in parentheses. Lines fully wrapped in
    parentheses count as English; everything else is Spanish.
    """
    spanish, english = [], []
    for line in reply.splitlines():
        if not line.strip():
            continue
        match = _TRANSLATION_LINE.match(line)
        if match:
            english.append(match.group(1).strip())
        else:
            spanish.append(line.strip())
    return "\n".join(spanish), " ".join(english)


def text_to_speech(spanish_text: str) -> bytes:
    """Return MP3 bytes of the text spoken with a Mexican Spanish voice."""
    buffer = io.BytesIO()
    gTTS(text=spanish_text, lang=config.TTS_LANG, tld=config.TTS_TLD).write_to_fp(buffer)
    return buffer.getvalue()
