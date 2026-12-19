# Agentic AI System — BSIT Part IV (SNA Assignment)

A basic Agentic AI application: Flask + MySQL (SQLite fallback locally),
Nginx, systemd, deployed on an AWS EC2 Ubuntu 22.04 VM (see
`AWS-DEPLOY-STEPS.md`). Deadline: **18 December 2026**.

## What the app does

Send an instruction to the agent (web UI at `/`, or `POST /api/agent`).
The agent plans, calls tools, and answers — and stores every request,
tool call and result in MySQL table `agent_history`.

**Two tools:**

1. **Calculator / data-analysis** — safely evaluates arithmetic (AST-based,
   no `eval()`) and summarises the numbers: count, sum, mean, min, max.
   Example: `Calculate 120 + 45 * 2` → `210`.
2. **Web-fetch** — fetches a public URL and returns its `<title>` + first
   500 characters of text. Timeout 10 s, 1 MB limit, no auth.
   Example: `Fetch https://example.com` → title "Example Domain".

**LLM:** if `OPENAI_API_KEY` is set, the agent calls an OpenAI-compatible
chat API (model from `OPENAI_MODEL`, default `gpt-4o-mini`) to summarise the
tool results. If no key is set, it uses a local rule-based planner and the
response is labelled `llm_used: false` — it never claims an LLM was used
when it was not.

## Files

| File | What it is |
|---|---|
| `app.py` | The Flask agent app (self-contained, UI + API + tools + DB) |
| `requirements.txt` | Flask 3.1.3, PyMySQL 1.2.3, gunicorn 22.0.0 |
| `schema.sql` | MySQL: `agent_db` + `agent_history` table |
| `.env.example` | Placeholders only — copy to `.env` on the server |
| `nginx.conf` | Nginx reverse proxy → 127.0.0.1:5000 |
| `webapp.service` | systemd unit (gunicorn, 2 workers) |
| `setup-ubuntu.sh` | EC2 setup: apt, ufw (22/80/443 only), venv, MySQL, Nginx, service |
| `AWS-DEPLOY-STEPS.md` | Exact EC2 steps + what screenshots to take |
| `REPORT-OUTLINE.md` | Technical report structure for the assignment |

No secrets, passwords or API keys are in any file in this folder.

## Run locally (no MySQL, no API key needed)

```bash
cd agentic-ai
# use the existing venv from the Cloud Campus work, or make a new one:
python3 -m venv venv && ./venv/bin/pip install -r requirements.txt
./venv/bin/python app.py
# open http://127.0.0.1:5000
```

Local runs use SQLite (`agent_history.db`, created automatically) and the
local rule-based planner. The UI and `/health` say so explicitly.

## Test the two tools (local)

```bash
# Health
curl -s http://127.0.0.1:5000/health

# Tool (a) — calculator
curl -s -X POST http://127.0.0.1:5000/api/agent \
  -H 'Content-Type: application/json' \
  -d '{"instruction": "Calculate 120 + 45 * 2"}'

# Tool (a) — number summary
curl -s -X POST http://127.0.0.1:5000/api/agent \
  -H 'Content-Type: application/json' \
  -d '{"instruction": "Sum 10, 20, 30 and 40"}'

# Tool (b) — web fetch
curl -s -X POST http://127.0.0.1:5000/api/agent \
  -H 'Content-Type: application/json' \
  -d '{"instruction": "Fetch https://example.com"}'

# Both tools in one instruction
curl -s -X POST http://127.0.0.1:5000/api/agent \
  -H 'Content-Type: application/json' \
  -d '{"instruction": "Calculate 10 + 20 and fetch https://example.com"}'

# Stored history
curl -s http://127.0.0.1:5000/api/history
```

## Run on EC2 with MySQL

See `AWS-DEPLOY-STEPS.md`. In short:

```bash
USE_MYSQL=1 DB_HOST=localhost DB_USER=agent_user \
DB_PASSWORD=<strong-password> DB_NAME=agent_db \
gunicorn -w 2 -b 127.0.0.1:5000 app:app
```

`/health` must show `"database": "MySQL"` on the deployed server before
that URL goes in the report.

## Local test results (2026-12-04, this machine, final run)

Verified locally with the existing venv (Flask 3.1.3, PyMySQL 1.2.3).
One bug was found and fixed during testing: the `/` in a URL was
falsely triggering the calculator — the planner now checks for
arithmetic on the instruction with URLs removed.

- `python -m py_compile app.py` — passed, no errors.
- `GET /health` — `{"status": "ok", "database": "SQLite", "history_rows": 3, "llm_configured": false}` (fallback, as expected locally).
- Fetch `Fetch https://example.com` — title "Example Domain", `tools_used: ["web_fetch"]`, `llm_used: false`.
- Calculator `Calculate 120 + 45 * 2` — result `210`, `tools_used: ["calculator"]`, `llm_used: false`.
- Both `Calculate 10 + 20 and fetch https://example.com` — `10 + 20 = 30` and title "Example Domain", `tools_used: ["web_fetch", "calculator"]`.
- History: 3 rows recorded in SQLite `agent_history.db` (`GET /api/history`).

No EC2 instance, public IP, or live URL exists yet — those are Tanveer's
next steps (AWS console sign-in, key pair, run `AWS-DEPLOY-STEPS.md`).
