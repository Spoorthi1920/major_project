# GaiaGuard Telangana (Flask API)

## Setup

From the project root (or this folder), install Python dependencies:

```powershell
pip install -r requirements.txt
```

Or only Flask stack:

```powershell
pip install -r flask_backend/requirements.txt
```

## Environment

Copy `flask_backend/.env.example` to `flask_backend/.env` and adjust values.

- `ADMIN_API_TOKEN` — required for all API calls (`X-Admin-Token` header).
- `GEE_ENABLED=true` plus `GEE_PROJECT` and optional `GEE_CREDENTIALS_JSON` for real Sentinel-2 analysis.
- `SIMULATE_SMS` / `SIMULATE_EMAIL` — set to `false` to send real Twilio / SMTP mail (when configured).

## Run

```powershell
cd flask_backend
python run.py
```

API: `http://127.0.0.1:5000/health`

Endpoints (all require header `X-Admin-Token: <ADMIN_API_TOKEN>`):

- `GET /regions`
- `GET /forests/<region_slug>`
- `GET /analyze/<region_slug>?period1_start&period1_end` — period 1 length is capped (default ≤3 days inclusive, `MAX_PERIOD_DAYS`). Period 2 is **derived** automatically (same length, starting the day after period 1 ends).
- `POST /verify` with JSON `{ "analysis_id", "decision": "legal" | "illegal" }`

SQLite contacts DB is created at `flask_backend/data/contacts.db` on first run.
