"""Streamlit web app: a deliberately simple UI.

All tutor logic lives in the `tutor/` package (start with tutor/session.py).
This file only handles layout, so the frontend can be restyled or rebuilt
freely. See docs/HANDOFF.md, "Frontend".

Run:  streamlit run app.py
"""

import streamlit as st

from tutor import config
from tutor.llm import MissingApiKeyError, ModelBusyError
from tutor.prompts import CORRECTION_MODES
from tutor.scenarios import SCENARIOS
from tutor.session import SessionOverError, TutorSession
from tutor.speech import text_to_speech
from login import logout_button, require_login  # NEW

st.set_page_config(page_title="Spanish Tutor", page_icon="💬")

#login info
username = require_login()


@st.cache_data(show_spinner=False, max_entries=200)
def speak(spanish_text: str) -> bytes:
    """Cached so old replies aren't re-synthesized on every rerun."""
    return text_to_speech(spanish_text)


# ---------------------------------------------------------------- sidebar: settings

with st.sidebar:
    #login info
    st.write(f"👤 Logged in as **{username}**")
    logout_button()
    st.divider()

    st.header("Settings")
    scenario_id = st.selectbox(
        "Scenario",
        options=list(SCENARIOS),
        format_func=lambda sid: SCENARIOS[sid].title,
    )
    mode = st.radio(
        "Correction style",
        CORRECTION_MODES,
        format_func={"guided": "Guided (hints first)", "direct": "Direct (show answer)"}.get,
    )
    show_english = st.toggle("Show English translation", value=True)
    voice_replies = st.toggle("Speak Lucía's replies", value=True)
    start_new = st.button("Start new conversation", type="primary", use_container_width=True)

if not config.get_api_key():
    st.error("No Gemini API key found. Copy `.env.example` to `.env`, add your key, and restart.")
    st.stop()

settings = (scenario_id, mode, show_english)
if start_new or "session" not in st.session_state or st.session_state.get("settings") != settings:
    # Changing a setting starts a fresh conversation (the system prompt changes).
    if "session" in st.session_state and len(st.session_state.session.messages) > 1:
        st.session_state.session.save()
    st.session_state.session = TutorSession(scenario_id=scenario_id, mode=mode, show_english=show_english)
    st.session_state.settings = settings
    st.session_state.autoplay_index = None
    st.session_state.saved = False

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
    if not st.session_state.saved:
        st.session_state.session.save()
        st.session_state.saved = True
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
