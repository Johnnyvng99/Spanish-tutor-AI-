"""TutorSession: the one object a frontend needs.

Typical use (any UI: Streamlit, Flask, terminal...):

    session = TutorSession(scenario_id="ordering_coffee", mode="guided")
    session.messages            # list[Message], starts with Lucía's greeting
    session.send_text("Yo quiero un café")        -> tutor Message
    session.send_audio(wav_bytes, "audio/wav")    -> (learner Message, tutor Message)
    session.seconds_left / session.is_over        # 5-minute cap
    session.save()                                # writes JSON to data/sessions/

The session does not know anything about how it is displayed.
"""

from __future__ import annotations

import json
import time
import uuid
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable

from . import config, llm
from .persona import DEFAULT_PERSONA, Persona
from .prompts import build_system_prompt
from .scenarios import DEFAULT_SCENARIO_ID, SCENARIOS
from .speech import split_reply

# Signature of the function that produces a tutor reply: (system_prompt,
# history) -> LLMReply (or a plain str). Swappable so tests and the eval
# harness can use a fake model or turn off model fallback.
ReplyFn = Callable[[str, list[dict]], "llm.LLMReply | str"]

# Gemini expects the conversation to start with a user turn, so we put this
# placeholder before the tutor's scripted greeting.
CONVERSATION_START = "(The learner walks up. The conversation begins.)"


@dataclass
class Message:
    role: str            # "learner" or "tutor"
    text: str            # full raw text (for tutor: Spanish + translation line)
    spanish: str = ""    # tutor only: the Spanish part (what gets spoken)
    english: str = ""    # tutor only: the translation, if any
    source: str = "typed"  # learner: "typed" or "voice"; tutor: "model" or "script"
    model: str = ""      # tutor only: which Gemini model wrote this reply
    created_at: float = field(default_factory=time.time)


class SessionOverError(RuntimeError):
    pass


class TutorSession:
    def __init__(
        self,
        scenario_id: str = DEFAULT_SCENARIO_ID,
        mode: str = "guided",
        show_english: bool = True,
        prompt_version: str = config.DEFAULT_PROMPT_VERSION,
        persona: Persona = DEFAULT_PERSONA,
        time_limit_seconds: int | None = config.SESSION_LIMIT_SECONDS,
        reply_fn: ReplyFn | None = None,
    ):
        self.id = uuid.uuid4().hex[:12]
        self.scenario = SCENARIOS[scenario_id]
        self.persona = persona
        self.mode = mode
        self.show_english = show_english
        self.prompt_version = prompt_version
        self.time_limit_seconds = time_limit_seconds
        self.started_at = time.time()
        self.system_prompt = build_system_prompt(
            persona, self.scenario, mode=mode, show_english=show_english, version=prompt_version
        )
        self._reply_fn = reply_fn or llm.generate_reply
        self.messages: list[Message] = [self._opening_message()]

    # ------------------------------------------------------------ timing

    @property
    def seconds_left(self) -> float | None:
        if self.time_limit_seconds is None:
            return None
        return max(0.0, self.time_limit_seconds - (time.time() - self.started_at))

    @property
    def is_over(self) -> bool:
        return self.seconds_left == 0

    # ------------------------------------------------------------ conversation

    def send_text(self, text: str, source: str = "typed") -> Message:
        """Add the learner's message and return the tutor's reply."""
        text = text.strip()
        if not text:
            raise ValueError("Empty message")
        if self.is_over:
            raise SessionOverError("This session's time limit has been reached.")

        self.messages.append(Message(role="learner", text=text, source=source))
        try:
            raw = self._reply_fn(self.system_prompt, self.model_history())
        except Exception:
            # Remove the learner turn so the history stays user/model alternating
            # and the UI can let them retry.
            self.messages.pop()
            raise
        if isinstance(raw, str):  # fake models in tests may return plain text
            raw = llm.LLMReply(text=raw, model="unknown")
        reply = self._make_tutor_message(raw.text, source="model", model=raw.model)
        self.messages.append(reply)
        return reply

    def send_audio(self, audio_bytes: bytes, mime_type: str = "audio/wav") -> tuple[Message, Message | None]:
        """Transcribe speech, then send it. Returns (learner_msg, tutor_msg).
        tutor_msg is None if the audio couldn't be understood."""
        transcript = llm.transcribe_audio(audio_bytes, mime_type)
        if not transcript or transcript.strip().lower() == "[inaudible]":
            return Message(role="learner", text="[inaudible]", source="voice"), None
        reply = self.send_text(transcript, source="voice")
        return self.messages[-2], reply

    def model_history(self) -> list[dict]:
        """Conversation in the format llm.generate_reply expects."""
        history = [{"role": "user", "text": CONVERSATION_START}]
        for m in self.messages:
            history.append({"role": "user" if m.role == "learner" else "model", "text": m.text})
        return history

    # ------------------------------------------------------------ saving

    def to_dict(self) -> dict:
        return {
            "session_id": self.id,
            "started_at": datetime.fromtimestamp(self.started_at, timezone.utc).isoformat(),
            "scenario_id": self.scenario.id,
            "persona": self.persona.name,
            "mode": self.mode,
            "show_english": self.show_english,
            "prompt_version": self.prompt_version,
            "model": config.MODEL_NAME,
            "messages": [asdict(m) for m in self.messages],
        }

    def save(self, directory: str | Path = config.SESSION_LOG_DIR) -> Path:
        """Write the conversation to JSON (for the future stats/review pages)."""
        path = Path(directory)
        path.mkdir(parents=True, exist_ok=True)
        file = path / f"{datetime.now():%Y%m%d-%H%M%S}_{self.id}.json"
        file.write_text(json.dumps(self.to_dict(), ensure_ascii=False, indent=2), encoding="utf-8")
        return file

    # ------------------------------------------------------------ helpers

    def _opening_message(self) -> Message:
        es, en = self.scenario.opening_line, self.scenario.opening_line_en
        text = f"{es}\n({en})" if self.show_english else es
        return self._make_tutor_message(text, source="script")

    @staticmethod
    def _make_tutor_message(raw: str, source: str, model: str = "") -> Message:
        spanish, english = split_reply(raw)
        return Message(role="tutor", text=raw, spanish=spanish or raw, english=english,
                       source=source, model=model)
