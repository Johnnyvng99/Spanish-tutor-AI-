"""Connection to the Supabase database (NEW FILE).

If SUPABASE_URL and SUPABASE_SECRET_KEY are set in .env, accounts and
conversations are stored in Supabase (they survive Render redeploys).
If they're NOT set, the app falls back to local files in data/, so
teammates can still run the app without a Supabase account.

The SECRET key bypasses Row Level Security, so it must only live in .env
locally and in Render's Environment tab. Never put it in code or GitHub.

Table setup: see docs/DATABASE.md.
"""

import os
from functools import lru_cache

from tutor import config  # noqa: F401  (importing config loads the .env file)

# Table names in Supabase
USERS_TABLE = "app_users"
CONVERSATIONS_TABLE = "conversations"


@lru_cache(maxsize=1)  # connect once, then reuse the same client
def get_database():
    """Return a Supabase client, or None if Supabase isn't set up in .env."""
    url = os.environ.get("SUPABASE_URL", "").strip()
    secret_key = os.environ.get("SUPABASE_SECRET_KEY", "").strip()
    if not url or not secret_key:
        return None

    # Imported here so the app still runs if someone hasn't installed supabase
    from supabase import create_client

    return create_client(url, secret_key)


def using_database() -> bool:
    """True if data goes to Supabase, False if it goes to local files."""
    return get_database() is not None