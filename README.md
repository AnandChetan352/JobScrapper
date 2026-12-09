# Global Job Intelligence Hub

Multi-source job aggregator: scrapes job boards and company career pages, normalizes salaries to INR, deduplicates across sources, and tracks applications in a personal pipeline.

## Features

- **Sources**: Naukri, LinkedIn, Indeed, Glassdoor, ZipRecruiter, Bayt, BDJobs (via JobSpy) + remote-job APIs (Himalayas, Jobicy, Remotive, RemoteOK, Arbeitnow)
- **Enrichment**: salary extraction → INR conversion (live FX), work-mode/seniority/experience inference, skill extraction, cross-board dedup
- **Tracker**: per-user application pipeline (New → Saved → Applied → Interview → Offer / Rejected / Ignored) with notes, stored in SQLite
- **UI**: Streamlit dashboard — job explorer, job inspector, market analytics, connector health

## Setup

```bash
pip install -r requirements.txt
streamlit run app.py
```

## Authentication (optional)

Sign-in is **optional** — all read features work anonymously. The application tracker (status + notes) requires a signed-in account so each user gets isolated data.

Auth is provider-agnostic: `auth/` defines an `AuthProvider` interface; `StreamlitOIDCProvider` (Streamlit's built-in `st.login("oidc")`) is the current implementation and works with any OIDC-compliant provider (Auth0, Keycloak, Google Workspace, Entra ID). To swap providers later, add a class implementing the interface and register it in `auth/factory.py`.

### Configure OIDC

1. Pick a provider — [Auth0](https://auth0.com) free tier is the easiest.
2. Register an OIDC app; set the callback URL to `https://<your-app>/.auth/oidc/callback` (Streamlit Community Cloud configures this for you; locally it's `http://localhost:8501/.auth/oidc/callback`).
3. Copy `.streamlit/secrets.example.toml` → `.streamlit/secrets.toml` and fill in:

```toml
AUTH_PROVIDER = "oidc"

[auth]
OIDC_CLIENT_ID = "..."
OIDC_CLIENT_SECRET = "..."
OIDC_SERVER_URL = "https://your-tenant.auth0.com/"
```

4. Restart `streamlit run app.py` — a sign-in widget appears in the header.

Without secrets configured the app still runs fully anonymous (tracker disabled). Set `AUTH_PROVIDER = "none"` to silence the configuration notice.

## Tests

```bash
pytest tests/
```
