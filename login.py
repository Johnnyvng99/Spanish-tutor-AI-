"""Login and sign-up screen for the Streamlit app.

Three ways in:
1. Team accounts from the APP_USERS line in .env:
       APP_USERS=johnny:pass123,ruben:pass456
2. Accounts people create themselves on the "Create account" tab.
   These are saved in data/users.json with HASHED passwords (the real
   password is never stored). data/ is git-ignored, so this file never
   goes to GitHub.
3. The "Testing mode" button: logs in as "tester" with no password.
   Hide it with ALLOW_TESTING_MODE=false in .env (do this on Render).

Where self-created accounts are stored:
- Supabase table "app_users" if SUPABASE_URL / SUPABASE_SECRET_KEY are in .env
  (survives Render redeploys)
- otherwise data/users.json (local testing only; Render wipes it)
"""

import hashlib
import hmac
import json
import os
import re
import secrets
from pathlib import Path

import streamlit as st

from database import USERS_TABLE, get_database  # NEW
from tutor import config  # noqa: F401  (importing config loads the .env file)

# Name used when someone clicks "Testing mode"
TESTER_USERNAME = "tester"

# Where self-created accounts are saved when Supabase isn't set up
USERS_FILE = Path(os.environ.get("USERS_FILE", "data/users.json"))

# Sign-up rules
USERNAME_PATTERN = re.compile(r"^[a-z0-9_]{3,20}$")  # 3-20 letters, numbers or _
MIN_PASSWORD_LENGTH = 6

# How many times the password is scrambled. Higher = harder to crack.
HASH_ITERATIONS = 200_000


# ---------------------------------------------------------------- settings

def testing_mode_allowed() -> bool:
    """Show the 'Testing mode' button unless ALLOW_TESTING_MODE=false in .env."""
    return os.environ.get("ALLOW_TESTING_MODE", "true").strip().lower() != "false"


def load_team_users() -> dict[str, str]:
    """Read APP_USERS from .env and return {username: password}."""
    raw_users = os.environ.get("APP_USERS", "")
    users = {}
    for pair in raw_users.split(","):
        if ":" in pair:
            username, password = pair.split(":", 1)
            users[username.strip().lower()] = password.strip()
    return users


# ---------------------------------------------------------------- password hashing

def hash_password(password: str) -> dict:
    """Scramble a password so the real one is never saved.

    A random "salt" is mixed in, so two people with the same password
    still get different hashes.
    """
    salt = secrets.token_hex(16)
    hashed = hashlib.pbkdf2_hmac("sha256", password.encode(), salt.encode(), HASH_ITERATIONS)
    return {"salt": salt, "hash": hashed.hex()}


def check_password(password: str, saved: dict) -> bool:
    """Scramble the typed password the same way and compare."""
    hashed = hashlib.pbkdf2_hmac("sha256", password.encode(), saved["salt"].encode(), HASH_ITERATIONS)
    return hmac.compare_digest(hashed.hex(), saved["hash"])


# ---------------------------------------------------------------- saved accounts
# CHANGED: uses Supabase when it's set up, otherwise data/users.json

def load_saved_users() -> dict[str, dict]:
    """Read data/users.json. Returns {} if the file doesn't exist yet."""
    if not USERS_FILE.exists():
        return {}
    return json.loads(USERS_FILE.read_text(encoding="utf-8"))


def get_saved_user(username: str) -> dict | None:
    """NEW: return {"salt": ..., "hash": ...} for one account, or None."""
    database = get_database()
    if database is not None:
        rows = database.table(USERS_TABLE).select("salt, hash").eq("username", username).execute().data
        return rows[0] if rows else None
    return load_saved_users().get(username)


def save_new_user(username: str, password: str) -> None:
    """Store one new account (password is hashed first)."""
    hashed = hash_password(password)

    # NEW: Supabase
    database = get_database()
    if database is not None:
        database.table(USERS_TABLE).insert({"username": username, **hashed}).execute()
        return

    # Local file (no Supabase)
    users = load_saved_users()
    users[username] = hashed
    USERS_FILE.parent.mkdir(parents=True, exist_ok=True)  # create data/ if needed
    USERS_FILE.write_text(json.dumps(users, indent=2), encoding="utf-8")


def username_taken(username: str) -> bool:
    return (
        username == TESTER_USERNAME
        or username in load_team_users()
        or get_saved_user(username) is not None  # CHANGED
    )


def password_is_correct(username: str, password: str) -> bool:
    """Check team accounts (.env) first, then self-created ones."""
    team_users = load_team_users()
    if username in team_users:
        return hmac.compare_digest(password, team_users[username])
    saved_user = get_saved_user(username)  # CHANGED
    if saved_user is not None:
        return check_password(password, saved_user)
    return False


def sign_up_problem(username: str, password: str, confirm: str) -> str | None:
    """Return an error message if the sign-up is invalid, otherwise None."""
    if not USERNAME_PATTERN.match(username):
        return "Username must be 3-20 characters: letters, numbers or _ only."
    if username_taken(username):
        return "That username is already taken."
    if len(password) < MIN_PASSWORD_LENGTH:
        return f"Password must be at least {MIN_PASSWORD_LENGTH} characters."
    if password != confirm:
        return "Passwords don't match."
    return None


# ---------------------------------------------------------------- screens

def _log_in_as(username: str) -> None:
    st.session_state.username = username
    st.rerun()  # reload the page, now logged in


def _login_tab() -> None:
    with st.form("login_form"):
        username = st.text_input("Username")
        password = st.text_input("Password", type="password")

        # Two buttons side by side: normal login and testing mode
        login_col, test_col = st.columns(2)
        with login_col:
            submitted = st.form_submit_button("Log in", type="primary", use_container_width=True)
        with test_col:
            testing_clicked = False
            if testing_mode_allowed():
                testing_clicked = st.form_submit_button("🧪 Testing mode", use_container_width=True)

    if testing_clicked:
        _log_in_as(TESTER_USERNAME)
    elif submitted:
        username = username.strip().lower()
        if password_is_correct(username, password):
            _log_in_as(username)
        else:
            st.error("Wrong username or password.")


def _create_account_tab() -> None:
    """Sign-up form. Saves the account, then logs the user in."""
    with st.form("signup_form"):
        username = st.text_input("Choose a username", help="3-20 characters: letters, numbers or _")
        password = st.text_input("Choose a password", type="password",
                                 help=f"At least {MIN_PASSWORD_LENGTH} characters")
        confirm = st.text_input("Confirm password", type="password")
        submitted = st.form_submit_button("Create account", type="primary", use_container_width=True)

    if submitted:
        username = username.strip().lower()
        problem = sign_up_problem(username, password, confirm)
        if problem:
            st.error(problem)
        else:
            save_new_user(username, password)
            _log_in_as(username)


def require_login() -> str:
    """Show the login / sign-up screen until the user logs in. Returns the username.

    Call this right after st.set_page_config(). If nobody is logged in,
    it shows the screen and stops the rest of the app from running.
    """
    # Already logged in? Skip the login screen.
    if st.session_state.get("username"):
        return st.session_state.username

    st.title("💬 Spanish Tutor")
    st.write("Practice Spanish conversation with Lucía. Log in or create an account to start.")

    # Two tabs on the same page
    login_tab, signup_tab = st.tabs(["Log in", "Create account"])
    with login_tab:
        _login_tab()
    with signup_tab:
        _create_account_tab()

    st.stop()  # don't show the tutor until logged in


def logout_button() -> None:
    """Show a 'Log out' button. history.py saves after every reply."""
    if st.button("Log out", use_container_width=True):
        st.session_state.clear()  # forget the user and their conversation
        st.rerun()