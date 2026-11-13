# Deployment

(For the background on why we use Streamlit and Render instead of Bluehost, see `docs/TECH_CHOICES.md`.)

## Recommendation: Render (free) + Ruben's domain via Bluehost DNS

**Why not host the app on Bluehost itself?** Bluehost's standard plans are
shared hosting built for PHP sites like WordPress. Streamlit needs a Python process
that runs all the time and keeps WebSocket connections open, which shared hosting
doesn't allow. A Bluehost VPS could run it, but it costs money and someone would
have to manage the Linux server.

**What Bluehost does give us:** the domain `linguainteractive.com`. We can keep the
domain at Bluehost and point a subdomain at the free Render app:

1. Deploy on Render (below). You get a URL like `spanish-tutor.onrender.com`.
2. In Render: Settings → Custom Domains → add `app.linguainteractive.com`.
3. In Bluehost: Domains → DNS → add a **CNAME** record: `app` → `spanish-tutor.onrender.com`.
4. Render issues a free HTTPS certificate. HTTPS is required for the mic to work.

| Option | Cost | Custom domain | Notes |
|---|---|---|---|
| **Render free** | $0 | ✅ | Sleeps after ~15 min idle (~1 min to wake). Disk is wiped on every redeploy and restart |
| Streamlit Community Cloud | $0 | ❌ (only a redirect) | Easiest deploy. The repo owner (Johnny) has to connect the repo |
| Bluehost shared | (already paid) | ✅ | Can't run Streamlit |
| Bluehost VPS | paid | ✅ | Works, but we'd be managing a server |

## Render steps

1. Push this repo to GitHub (Render reads `render.yaml`).
2. render.com → New → **Blueprint** → select the repo.
3. Set `GEMINI_API_KEY` in the service's Environment settings. Never put it in code.
4. Deploy. Every push to the deployed branch redeploys automatically.

## Streamlit Community Cloud (alternative)

share.streamlit.io → New app → repo, branch, `app.py` → Advanced settings →
Secrets: `GEMINI_API_KEY = "..."`. (Streamlit puts secrets in environment variables,
so `tutor/config.py` picks it up.)
