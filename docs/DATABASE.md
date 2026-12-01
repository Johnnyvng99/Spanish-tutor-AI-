# Database (Supabase)

Accounts and conversation history are stored in Supabase so they survive
Render redeploys. Without Supabase settings in `.env`, the app falls back to
local files in `data/` (fine for local testing).

**Teammates:** you don't need your own project. Ask Johnny for the team's
`SUPABASE_URL` and `SUPABASE_SECRET_KEY` (sent privately, never in GitHub or
group chats) and skip to step 2.

## 1. Create the project (I ALREADY DID THIS, but here was what I did)

1. Go to supabase.com, sign in, and create a new project (free tier).
   Under **Data access**, use these settings:
   - Enable Data API: **on** (the Python library needs it)
   - Grant API access to new tables automatically: **off** (the grants below handle it)
   - Enable RLS on new tables automatically: **on**
2. Open **SQL Editor**, paste the SQL below, and click **Run**.

```sql
-- Accounts created on the "Create account" tab.
-- Passwords are never stored, only a salted hash.
create table app_users (
  username   text primary key,
  salt       text not null,
  hash       text not null,
  created_at timestamptz not null default now()
);

-- One row per conversation. "data" holds the whole conversation as JSON.
-- (No link to app_users, because "tester" and the .env team accounts aren't in that table.)
create table conversations (
  id          text primary key,
  username    text not null,
  scenario_id text,
  started_at  timestamptz not null,
  updated_at  timestamptz not null default now(),
  data        jsonb not null
);

create index conversations_username_idx on conversations (username, started_at desc);

-- Turn on Row Level Security with NO policies: public (publishable) keys
-- can't read or write these tables. The app uses the secret key, which
-- bypasses RLS.
alter table app_users enable row level security;
alter table conversations enable row level security;

-- Let ONLY the secret key (service_role) use these tables through the Data API.
-- New Supabase projects don't grant this automatically anymore; without it
-- every query fails with "permission denied".
grant select, insert, update, delete on table public.app_users to service_role;
grant select, insert, update, delete on table public.conversations to service_role;
```

Only run this once. Running it again gives `relation "app_users" already exists`,
which is harmless.

## 2. Add the keys to `.env`

In Supabase: **Project Settings → API Keys** (secret key) and
**Project Settings → Data API** (project URL).

```
SUPABASE_URL=https://<your-project-id>.supabase.co
SUPABASE_SECRET_KEY=sb_secret_...
```

- The URL must end at `.supabase.co`. If you copy it from the Data API page,
  **delete the `/rest/v1/` at the end**, or you'll get error `PGRST125`
  ("Invalid path specified in request URL").
- Use the **secret** key (`sb_secret_...`), not the publishable one.
- The secret key has full access to the database. Keep it in `.env` and in
  Render's Environment tab only. Never commit it.

## 3. Install and run

```powershell
pip install -r requirements.txt
streamlit run app.py
```

Restart the app after editing `.env` (Ctrl+C, then `streamlit run app.py`).
It only reads `.env` when it starts.

## Troubleshooting

| Error | Fix |
|---|---|
| `PGRST125` Invalid path specified in request URL | Remove `/rest/v1/` from the end of `SUPABASE_URL` |
| `42501` permission denied for table | Run the two `grant ... to service_role;` lines again |
| Invalid API key / 401 | Recopy the **secret** key, no quotes or spaces |
| New accounts go to `data/users.json` instead | `.env` is missing a `SUPABASE_` line, or the app wasn't restarted |

## Checking the data

Supabase → **Table Editor** shows `app_users` and `conversations`.
Click a row in `conversations` to see the full transcript in the `data` column.