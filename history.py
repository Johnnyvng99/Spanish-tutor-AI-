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
from datetime import datetime, timezone
from pathlib import Path

import streamlit as st

from database import CONVERSATIONS_TABLE, get_database  # NEW
from tutor import config
from tutor.scenarios import SCENARIOS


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