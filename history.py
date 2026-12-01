"""Conversation history: saving and viewing a user's past conversations.

Each conversation is saved as:

    data/sessions/<username>/<conversation id>.json

It's saved after EVERY reply (the same file is overwritten), so nothing is
lost if the user just closes the tab. data/ is git-ignored.

CHANGED: if Supabase is set up in .env, conversations go to the
"conversations" table instead (survives Render redeploys). Otherwise they
go to the local files above. See database.py.
"""

import json
import time
from datetime import datetime, timezone
from pathlib import Path

import streamlit as st

from database import CONVERSATIONS_TABLE, get_database
from tutor import config
from tutor.prompts import CORRECTION_MODES, PROMPT_VERSIONS
from tutor.scenarios import SCENARIOS
from tutor.session import Message, TutorSession

# NEW: sidebar page names (app.py imports these, so both files use the same text)
PRACTICE_PAGE = "💬 Practice"
HISTORY_PAGE = "📜 My conversations"


# ---------------------------------------------------------------- saving / loading

def user_folder(username: str) -> Path:
    """Folder that holds one user's conversations."""
    return Path(config.SESSION_LOG_DIR) / username


def save_conversation(session, username: str) -> None:
    """Save (or overwrite) this conversation."""
    conversation = session.to_dict()
    conversation["username"] = username  # so the record says who it belongs to

    # NEW: Supabase. upsert = insert, or update if this id already exists
    database = get_database()
    if database is not None:
        database.table(CONVERSATIONS_TABLE).upsert({
            "id": session.id,
            "username": username,
            "scenario_id": conversation["scenario_id"],
            "started_at": conversation["started_at"],
            "updated_at": datetime.now(timezone.utc).isoformat(),
            "data": conversation,  # the whole conversation as JSON
        }).execute()
        return

    # Local files (no Supabase)
    folder = user_folder(username)
    folder.mkdir(parents=True, exist_ok=True)  # create the folder if needed
    file = folder / f"{session.id}.json"
    file.write_text(json.dumps(conversation, ensure_ascii=False, indent=2), encoding="utf-8")


def load_conversations(username: str) -> list[dict]:
    """Return all of a user's saved conversations, newest first."""
    # NEW: Supabase
    database = get_database()
    if database is not None:
        rows = (
            database.table(CONVERSATIONS_TABLE)
            .select("data")
            .eq("username", username)
            .order("started_at", desc=True)
            .execute()
            .data
        )
        return [row["data"] for row in rows]

    # Local files (no Supabase)
    folder = user_folder(username)
    if not folder.exists():
        return []

    conversations = []
    for file in folder.glob("*.json"):
        try:
            conversations.append(json.loads(file.read_text(encoding="utf-8")))
        except (json.JSONDecodeError, OSError):
            continue  # skip a broken file instead of crashing the page

    conversations.sort(key=lambda convo: convo.get("started_at", ""), reverse=True)
    return conversations


# ---------------------------------------------------------------- NEW: continue a conversation

def can_continue(convo: dict) -> bool:
    """Only conversations whose scenario and correction style still exist."""
    return convo.get("scenario_id") in SCENARIOS and convo.get("mode") in CORRECTION_MODES


def rebuild_session(convo: dict) -> TutorSession:
    """Turn a saved conversation back into a live TutorSession."""
    prompt_version = convo.get("prompt_version")
    if prompt_version not in PROMPT_VERSIONS:
        prompt_version = config.DEFAULT_PROMPT_VERSION

    session = TutorSession(
        scenario_id=convo["scenario_id"],
        mode=convo["mode"],
        show_english=convo.get("show_english", True),
        prompt_version=prompt_version,
    )

    # Same id, so new replies keep saving to the SAME record (not a new one)
    session.id = convo["session_id"]

    # Put the old messages back (saved as dicts, Message needs real objects)
    session.messages = [Message(**msg) for msg in convo["messages"]]

    # Keep the original start date, but give a fresh 5-minute timer from now:
    # the time limit = time already passed + the normal limit.
    original_start = datetime.fromisoformat(convo["started_at"]).timestamp()
    session.started_at = original_start
    if session.time_limit_seconds is not None:
        time_already_passed = time.time() - original_start
        session.time_limit_seconds = time_already_passed + config.SESSION_LIMIT_SECONDS

    return session


def _continue_conversation(convo: dict) -> None:
    """Runs when 'Continue' is clicked (before the page reloads).

    Loads the conversation and switches to the Practice page with the
    sidebar settings matching this conversation.
    """
    session = rebuild_session(convo)
    st.session_state.session = session
    st.session_state.autoplay_index = None

    # Make the sidebar settings match, so app.py doesn't start a new conversation
    st.session_state.scenario_id = session.scenario.id
    st.session_state.mode = session.mode
    st.session_state.show_english = session.show_english
    st.session_state.settings = (session.scenario.id, session.mode, session.show_english)

    st.session_state.page = PRACTICE_PAGE  # switch to the Practice page


# ---------------------------------------------------------------- page

def _format_date(iso_text: str) -> str:
    """'2026-11-30T23:10:00+00:00' -> 'Nov 30, 2026 · 06:10 PM' (local time)."""
    try:
        return datetime.fromisoformat(iso_text).astimezone().strftime("%b %d, %Y · %I:%M %p")
    except ValueError:
        return "Unknown date"


def show_history_page(username: str) -> None:
    """The 'My conversations' page: one expandable box per conversation."""
    st.title("📜 My conversations")

    conversations = load_conversations(username)
    if not conversations:
        st.info("No conversations yet. Pick 💬 Practice in the sidebar to start one!")
        return

    st.caption(f"{len(conversations)} conversation(s), newest first")

    for convo in conversations:
        messages = convo.get("messages", [])
        scenario = SCENARIOS.get(convo.get("scenario_id", ""))
        scenario_title = scenario.title if scenario else "Conversation"
        learner_turn_count = sum(1 for msg in messages if msg.get("role") == "learner")

        label = (
            f"{scenario_title} · {_format_date(convo.get('started_at', ''))} · "
            f"{learner_turn_count} message(s) from you"
        )
        with st.expander(label):
            st.caption(f"Correction style: {convo.get('mode', '?')} · Partner: {convo.get('persona', '?')}")

            # NEW: Continue button (key must be unique for each conversation)
            if can_continue(convo):
                st.button(
                    "▶️ Continue this conversation",
                    key=f"continue_{convo['session_id']}",
                    on_click=_continue_conversation,
                    args=(convo,),
                    type="primary",
                )

            # Same bubble style as the Practice page
            for msg in messages:
                if msg.get("role") == "tutor":
                    with st.chat_message("assistant", avatar="🧑🏽"):
                        st.markdown(msg.get("spanish") or msg.get("text", ""))
                        if msg.get("english"):
                            st.caption(msg["english"])
                else:
                    with st.chat_message("user"):
                        st.markdown(msg.get("text", ""))
                        if msg.get("source") == "voice":
                            st.caption("🎤 transcribed from speech")