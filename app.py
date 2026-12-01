"""Streamlit web app: a deliberately simple UI.

All tutor logic lives in the `tutor/` package (start with tutor/session.py).
This file only handles layout, so the frontend can be restyled or rebuilt
freely. See docs/HANDOFF.md, "Frontend".

Run: streamlit run app.py
"""

import streamlit as st

from tutor import config
from tutor.llm import MissingApiKeyError, ModelBusyError
from tutor.prompts import CORRECTION_MODES
from tutor.scenarios import SCENARIOS
from tutor.session import SessionOverError, TutorSession
from tutor.speech import text_to_speech
from login import logout_button, require_login
from history import HISTORY_PAGE, PRACTICE_PAGE, save_conversation, show_history_page  # CHANGED

st.set_page_config(page_title="Spanish Tutor", page_icon="💬")

# Show the login screen until the user logs in
username = require_login()


@st.cache_data(show_spinner=False, max_entries=200)
def speak(spanish_text: str) -> bytes:
    """Cached so old replies aren't re-synthesized on every rerun."""
    return text_to_speech(spanish_text)


# ---------------------------------------------------------------- sidebar menu
# (PRACTICE_PAGE and HISTORY_PAGE come from history.py)

with st.sidebar:
    st.write(f"👤 Logged in as **{username}**")
    logout_button()
    st.divider()
    # CHANGED: key="page" lets the Continue button switch pages
    page = st.radio("Menu", [PRACTICE_PAGE, HISTORY_PAGE], label_visibility="collapsed", key="page")
    st.divider()

# The history page is a separate screen, so stop after showing it
if page == HISTORY_PAGE:
    show_history_page(username)
    st.stop()

# ---------------------------------------------------------------- sidebar: settings

# CHANGED: each setting has a key, so Continue can set them to match the old conversation
st.session_state.setdefault("show_english", True)  # NEW: English on by default (set here, not in the toggle)

with st.sidebar:
    st.header("Settings")
    scenario_id = st.selectbox(
        "Scenario",
        options=list(SCENARIOS),
        format_func=lambda sid: SCENARIOS[sid].title,
        key="scenario_id",
    )
    mode = st.radio(
        "Correction style",
        CORRECTION_MODES,
        format_func={"guided": "Guided (hints first)", "direct": "Direct (show answer)"}.get,
        key="mode",
    )
    show_english = st.toggle("Show English translation", key="show_english")
    voice_replies = st.toggle("Speak Lucía's replies", value=True)
    start_new = st.button("Start new conversation", type="primary", use_container_width=True)

if not config.get_api_key():
    st.error("No Gemini API key found. Copy `.env.example` to `.env`, add your key, and restart.")
    st.stop()

settings = (scenario_id, mode, show_english)
if start_new or "session" not in st.session_state or st.session_state.get("settings") != settings:
    # Changing a setting starts a fresh conversation (the system prompt changes).
    # CHANGED: no save here anymore. Conversations are saved after every reply.
    st.session_state.session = TutorSession(scenario_id=scenario_id, mode=mode, show_english=show_english)
    st.session_state.settings = settings
    st.session_state.autoplay_index = None

session: TutorSession = st.session_state.session

# ---------------------------------------------------------------- header

st.title(f"☕ {session.scenario.title}")
st.caption(f"Talking with {session.persona.name} · Goals: " + "; ".join(session.scenario.goals))

if session.seconds_left is not None:
    mins, secs = divmod(int(session.seconds_left), 60)
    st.caption(f"⏱️ Time left: {mins}:{secs:02d}")

# ---------------------------------------------------------------- transcript

for i, msg in enumerate(session.messages):
    if msg.role == "tutor":
        with st.chat_message("assistant", avatar="🧑🏽"):
            st.markdown(msg.spanish)
            if msg.english:
                st.caption(msg.english)
            if voice_replies:
                try:
                    st.audio(speak(msg.spanish), format="audio/mp3",
                             autoplay=(i == st.session_state.autoplay_index))
                except Exception as e:  # TTS needs internet; don't break the chat
                    st.caption(f"(voice unavailable: {e})")
    else:
        with st.chat_message("user"):
            st.markdown(msg.text)
            if msg.source == "voice":
                st.caption("🎤 transcribed from speech")

# Only autoplay a reply once, right after it arrives (not on later reruns).
st.session_state.autoplay_index = None

# ---------------------------------------------------------------- input

if session.is_over:
    # CHANGED: already saved after the last reply, so no save needed here
    st.info("⏱️ Time's up! Nice work. Start a new conversation from the sidebar.")
    st.stop()

user_input = st.chat_input("Escribe en español, or press the mic to speak…", accept_audio=True)

if user_input:
    try:
        with st.spinner(f"{session.persona.name} está escribiendo…"):
            if user_input.audio is not None:
                learner, reply = session.send_audio(user_input.audio.getvalue(), user_input.audio.type or "audio/wav")
                if reply is None:
                    st.warning("Sorry, I couldn't hear that. Please try again.")
                    st.stop()
            elif user_input.text.strip():
                session.send_text(user_input.text)
            st.session_state.autoplay_index = len(session.messages) - 1
        # NEW: save after every reply, so closing the tab doesn't lose anything
        save_conversation(session, username)
    except MissingApiKeyError as e:
        st.error(str(e))
    except ModelBusyError:
        st.warning(
            f"{session.persona.name} couldn't answer: Google's AI servers are busy right now. "
            "Your message wasn't sent. Please wait a few seconds and send it again."
        )
        st.stop()
    except SessionOverError:
        pass  # handled on the rerun below
    except Exception as e:
        # Bad key, wrong model name, timeout, rate limit, etc.
        st.error(f"Something went wrong talking to the AI: {e}")
        st.stop()
    st.rerun()