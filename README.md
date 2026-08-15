# Monitor Hackathon

An automated incident response pipeline: detect production errors from logs, analyze them with AI, notify your team by email, optionally open a GitHub PR, and visualize everything in a dashboard.

Built for hackathon demos — one `docker compose up` runs the full stack.

---

## Table of contents

1. [The problem and the idea](#the-problem-and-the-idea)
2. [High-level architecture](#high-level-architecture)
3. [End-to-end flow](#end-to-end-flow)
4. [Why each technology](#why-each-technology)
5. [Project structure](#project-structure)
6. [Services and ports](#services-and-ports)
7. [Django API](#django-api)
8. [Sample app](#sample-app)
9. [Observability stack (Loki + Grafana)](#observability-stack-loki--grafana)
10. [Dashboard (Next.js)](#dashboard-nextjs)
11. [AI fix generation](#ai-fix-generation)
12. [Email alerts (Resend)](#email-alerts-resend)
13. [GitHub PR automation (optional)](#github-pr-automation-optional)
14. [Configuration reference](#configuration-reference)
15. [Getting started](#getting-started)
16. [Demo script for judges](#demo-script-for-judges)
17. [API reference](#api-reference)
18. [Troubleshooting](#troubleshooting)

---

## The problem and the idea

When something breaks in production, the typical manual flow is painful:

1. Someone notices an error (or a customer reports it)
2. An engineer digs through logs
3. They reproduce, diagnose, and write a fix
4. They open a PR and notify the team

That takes time. For a hackathon demo, we automate as much of that as possible:

| Step | Manual | This project |
|------|--------|--------------|
| Detect error | Human watches logs | Grafana alert on Loki log pattern |
| Gather context | Copy/paste from log viewer | Django queries Loki automatically |
| Diagnose | Engineer reads stack trace | Gemini analyzes logs + stack trace |
| Notify team | Slack message / email | Resend HTML email on new incident |
| Fix | Write code | AI suggests fix; optional GitHub PR |
| Track status | Spreadsheet / Jira | Django DB + Next.js dashboard |

The **Django API** is the brain. Everything else feeds into it or displays what it recorded.

---

## High-level architecture

```
┌─────────────┐     push logs      ┌──────┐     query      ┌─────────┐
│ sample-app  │ ─────────────────► │ Loki │ ◄───────────── │ Grafana │
│  (Flask)    │                    └──────┘                └────┬────┘
└──────┬──────┘                         ▲                       │
       │                                │                       │ alert webhook
       │ GET /error                     │                       ▼
       │ (demo trigger)                 │              ┌─────────────────┐
       │                                └──────────────│   django-api    │
       │                                               │  (orchestrator) │
       │                                               └────────┬────────┘
       │                                                        │
       │                    ┌───────────────────────────────────┼────────────────────┐
       │                    │                                   │                    │
       │                    ▼                                   ▼                    ▼
       │              ┌──────────┐                      ┌─────────────┐      ┌─────────────┐
       │              │  SQLite  │                      │ Gemini API  │      │   Resend    │
       │              │ incidents│                      │  (AI fix)   │      │   (email)   │
       │              └────┬─────┘                      └─────────────┘      └─────────────┘
       │                   │
       │                   │ REST API
       │                   ▼
       │            ┌─────────────┐
       └───────────►│  dashboard  │  Next.js + shadcn UI
                    │  (port 3001)│
                    └─────────────┘
```

---

## End-to-end flow

Here is exactly what happens when an error occurs:

### 1. Error is thrown

The **sample-app** (Flask) exposes `GET /error`, which raises a `RuntimeError` and catches it to build a structured JSON log entry:

```json
{
  "level": "error",
  "message": "Demo error from sample-app - division by zero in checkout",
  "stack_trace": "Traceback (most recent call last):\n...",
  "service": "sample-app"
}
```

### 2. Logs are pushed to Loki

The sample app POSTs to Loki's push API:

```
POST http://loki:3100/loki/api/v1/push
```

Labels on the stream: `job`, `service`, `level=error`. This lets Grafana and Django query errors by service.

### 3. Grafana detects the error

A provisioned alert rule runs every minute:

```logql
count_over_time({service="sample-app", level="error"}[5m])
```

When the count is greater than zero, Grafana fires an alert and sends a webhook to Django:

```
POST http://django-api:8000/api/webhooks/grafana/
```

Using Docker network hostnames means Grafana can reach Django without ngrok.

### 4. Django creates an incident

The webhook view (`grafana_webhook`):

1. Parses the Grafana payload (labels, annotations)
2. Builds a **fingerprint** = `SHA256(service + error_message)[:16]` for deduplication
3. Creates an `Incident` record (or skips if duplicate with PR already created)

### 5. Django fetches log context from Loki

`loki_client.fetch_context()` queries:

```logql
{service="sample-app"} | json | level="error"
```

It pulls recent log lines and extracts `message` and `stack_trace` from JSON payloads.

### 6. AI generates a fix suggestion

`ai_client.generate_fix()` sends logs + stack trace to **Gemini** (default) or **DeepSeek**:

- Returns JSON: `explanation`, `fix_summary`, `file_path`, `file_content`, `branch_name`
- Stored on a `PullRequest` record linked to the incident

### 7. Optional: GitHub PR

If `GITHUB_TOKEN` and `GITHUB_REPO` are set, `github_client.open_pr()`:

1. Creates a branch
2. Commits the AI-suggested file change
3. Opens a pull request
4. Updates incident status to `pr_created`

### 8. Email notification

On **new** incidents, `email_client.send_incident_alert()` sends an HTML email via **Resend** containing:

- Error message and stack trace
- AI explanation (if generated)
- Link to the dashboard incident page

### 9. Dashboard displays everything

The **Next.js dashboard** polls the Django REST API and shows:

- Stats (total, new, PRs, AI suggestions)
- Charts (volume over time, by service)
- Incident table with AI suggestion previews
- Detail page with full AI analysis

---

## Why each technology

| Technology | Role | Why this choice |
|------------|------|-----------------|
| **Loki** | Log aggregation | Lightweight, pairs natively with Grafana, easy push API for apps |
| **Grafana** | Alerting + exploration | Industry standard; provisioned rules + webhooks out of the box |
| **Django + DRF** | Orchestration API | Fast to build models, admin, REST endpoints; good for hackathon CRUD |
| **Gemini** | AI analysis | Free tier via Google AI Studio; good for structured JSON fix output |
| **DeepSeek** | AI alternative | OpenAI-compatible API; swap via `AI_PROVIDER=deepseek` |
| **Resend** | Transactional email | Simple Django integration via django-anymail; good deliverability |
| **Next.js + shadcn** | Dashboard UI | Modern React stack; `@efferd/dashboard-3` block for polished layout |
| **Docker Compose** | Local dev / demo | One command brings up the entire pipeline |
| **SQLite** | Persistence | Zero config; fine for demo (swap to Postgres for production) |

---

## Project structure

```
monitor-hackathon/
├── docker-compose.yml          # Full stack orchestration
├── README.md                   # This file
│
├── django-api/                 # Core orchestrator
│   ├── config/                 # Django settings, URLs
│   ├── incidents/              # Main app
│   │   ├── models.py           # Incident, PullRequest
│   │   ├── views.py            # Webhook + REST endpoints
│   │   ├── serializers.py
│   │   ├── admin.py            # Free admin UI at /admin/
│   │   └── services/
│   │       ├── loki_client.py  # Query Loki for log context
│   │       ├── ai_client.py    # Gemini / DeepSeek fix generation
│   │       ├── github_client.py# Optional PR creation
│   │       └── email_client.py # Resend incident alerts
│   ├── templates/emails/       # HTML email templates
│   ├── .env                    # Secrets (not committed)
│   └── Dockerfile
│
├── sample-app/                 # "Victim" app that throws errors
│   └── app.py                  # Flask + Loki push
│
├── loki/
│   └── loki-config.yml         # Loki single-node config
│
├── grafana/provisioning/
│   ├── datasources/loki.yml    # Auto-configure Loki datasource
│   └── alerting/rules.yml      # Alert rule + webhook contact point
│
└── dashboard/                  # Next.js monitoring UI
    ├── src/app/                # Pages (/, /incidents, /incidents/[id])
    ├── src/components/         # shadcn + @efferd/dashboard-3
    └── src/lib/api.ts          # Django API client
```

---

## Services and ports

| Service | Port | URL | Purpose |
|---------|------|-----|---------|
| django-api | 8000 | http://localhost:8000 | REST API + webhook receiver |
| grafana | 3000 | http://localhost:3000 | Log exploration + alerting |
| loki | 3100 | http://localhost:3100 | Log storage |
| sample-app | 5001 | http://localhost:5001 | Demo error generator |
| dashboard | 3001 | http://localhost:3001 | Incident monitoring UI |

> Port 5001 is used instead of 5000 because Windows often blocks 5000.  
> Port 3001 avoids conflict with Grafana on 3000.

---

## Django API

### Data models

**Incident**
- `fingerprint` — dedupe hash (service + error message)
- `service_name` — e.g. `sample-app`
- `error_message`, `stack_trace`
- `status` — `new` | `pr_created` | `ignored`
- `created_at`

**PullRequest** (1:1 with Incident)
- `url` — GitHub PR URL or dashboard fallback
- `branch_name` — e.g. `fix/incident-7`
- `explanation` — AI-generated root cause analysis

### Service layer

Business logic lives in `incidents/services/`, not in views. Views orchestrate; services do the work. This keeps the webhook handler readable and makes each integration testable in isolation.

### Admin panel

Visit http://localhost:8000/admin/ after creating a superuser:

```bash
docker compose exec django-api python manage.py createsuperuser
```

Useful for demos when you want to show raw DB records without the custom dashboard.

---

## Sample app

A minimal Flask app that simulates a production service:

| Endpoint | Behavior |
|----------|----------|
| `GET /health` | Returns OK + Loki URL |
| `GET /error` | Raises error, pushes JSON log to Loki, returns 500 |

In a real deployment, your app would push logs the same way (or use Promtail to scrape log files). The push API is the simplest path for a hackathon.

---

## Observability stack (Loki + Grafana)

### Loki

- Receives log streams via HTTP push
- Stores labels + log lines (not full-text indexing of message body — uses LogQL at query time)
- Config: `loki/loki-config.yml` (filesystem storage, single node)

### Grafana

- **Datasource** provisioned automatically → points at `http://loki:3100`
- **Alert rule** provisioned in `grafana/provisioning/alerting/rules.yml`:
  - Fires when error logs appear for `sample-app` in the last 5 minutes
  - Sends webhook to `http://django-api:8000/api/webhooks/grafana/`
- Anonymous admin enabled for demo (no login screen)

### Exploring logs manually

In Grafana → Explore → Loki:

```logql
{service="sample-app", level="error"}
```

---

## Dashboard (Next.js)

Built with **Next.js 16**, **TypeScript**, **shadcn/ui**, and the **@efferd/dashboard-3** block.

### Pages

| Route | Description |
|-------|-------------|
| `/` | Overview: stats, charts, recent incidents, AI suggestions, system health |
| `/incidents` | Full incident table with AI suggestion column |
| `/incidents/[id]` | Detail: error, stack trace, AI panel, metadata |

### Data fetching

Server components call Django via `src/lib/api.ts`:

- `API_URL` — used server-side inside Docker (`http://django-api:8000`)
- `NEXT_PUBLIC_API_URL` — used for browser-side links (`http://localhost:8000`)

Pages revalidate every 10 seconds (ISR) so the UI stays fresh without client polling.

### Local dev

```bash
cd dashboard
npm install
npm run dev    # http://localhost:3001
```

---

## AI fix generation

### Provider selection

Set in `django-api/.env`:

```env
AI_PROVIDER=gemini          # default
GEMINI_API_KEY=...
GEMINI_MODEL=gemini-flash-latest
```

Or for DeepSeek:

```env
AI_PROVIDER=deepseek
DEEPSEEK_API_KEY=...
DEEPSEEK_MODEL=deepseek-chat
```

### Why Gemini for hackathons

- Free tier on [Google AI Studio](https://aistudio.google.com/apikey)
- New `AQ.*` auth keys use `x-goog-api-key` header
- `gemini-flash-latest` alias tracks the current free-tier model

### What the AI returns

```json
{
  "explanation": "Root cause in plain English",
  "fix_summary": "One-line fix description",
  "file_path": "app.py",
  "file_content": "Suggested code snippet",
  "branch_name": "fix/incident-42"
}
```

The explanation is stored on `PullRequest.explanation` and shown in the dashboard and email.

---

## Email alerts (Resend)

Uses [django-anymail](https://anymail.dev/) with the Resend backend.

### Setup

```env
RESEND_API_KEY=re_...
RESEND_ALERT_EMAIL=you@example.com
RESEND_FROM_EMAIL=Monitor Hackathon <onboarding@resend.dev>
DASHBOARD_URL=http://localhost:3001
```

**Testing:** With `onboarding@resend.dev`, Resend only delivers to the email address on your Resend account. For production, verify your domain and use `alerts@yourdomain.com`.

### When emails send

- On **new** incidents (first time a fingerprint is seen)
- After AI analysis completes (includes explanation in email)
- Not on duplicate alerts for the same fingerprint

Template: `django-api/templates/emails/incident_alert.html`

---

## GitHub PR automation (optional)

```env
GITHUB_TOKEN=ghp_...
GITHUB_REPO=owner/repo-name
```

When configured, after AI generates a fix:

1. Creates branch `fix/incident-{id}`
2. Updates or creates the suggested file
3. Opens a PR with AI explanation in the body
4. Sets incident status to `pr_created`

If not configured, a `PullRequest` record is still created with the AI explanation and a dashboard link.

---

## Configuration reference

All secrets go in `django-api/.env` (copy from `.env.example`):

| Variable | Required | Description |
|----------|----------|-------------|
| `DJANGO_SECRET_KEY` | Yes | Django secret |
| `LOKI_URL` | Yes | `http://loki:3100` in Docker |
| `GEMINI_API_KEY` | For AI | Google AI Studio key |
| `GEMINI_MODEL` | No | Default: `gemini-flash-latest` |
| `AI_PROVIDER` | No | `gemini` or `deepseek` |
| `RESEND_API_KEY` | For email | Resend API key |
| `RESEND_ALERT_EMAIL` | For email | Recipient address |
| `RESEND_FROM_EMAIL` | No | Sender (default: onboarding@resend.dev) |
| `DASHBOARD_URL` | No | Link in emails (default: localhost:3001) |
| `GITHUB_TOKEN` | Optional | GitHub PAT with repo scope |
| `GITHUB_REPO` | Optional | `owner/repo` |
| `SLACK_WEBHOOK_URL` | Optional | Slack incoming webhook |

Dashboard env (`dashboard/.env.local`):

| Variable | Description |
|----------|-------------|
| `API_URL` | Django URL for server-side fetch |
| `NEXT_PUBLIC_API_URL` | Django URL for browser |

---

## Getting started

### Prerequisites

- Docker Desktop
- Node.js 20+ (for local dashboard dev)

### 1. Clone and configure

```bash
cp django-api/.env.example django-api/.env
# Edit .env — add GEMINI_API_KEY, RESEND_API_KEY, RESEND_ALERT_EMAIL
```

### 2. Start the stack

```bash
docker compose up --build
```

### 3. Verify services

```bash
curl http://localhost:8000/api/health/
curl http://localhost:5001/health
curl http://localhost:3001
```

### 4. Trigger a demo error

```bash
curl http://localhost:5001/error
```

Wait up to 1 minute for Grafana alert → Django webhook → AI → email.

Or hit the webhook directly:

```bash
curl -X POST http://localhost:8000/api/webhooks/grafana/ \
  -H "Content-Type: application/json" \
  -d '{"status":"firing","alerts":[{"labels":{"service":"sample-app"},"annotations":{"summary":"Manual test error"}}]}'
```

### 5. View results

- Dashboard: http://localhost:3001/incidents
- Django admin: http://localhost:8000/admin/
- Grafana: http://localhost:3000
- Your inbox (if Resend configured)

---

## Demo script for judges

A 3-minute walkthrough:

1. **Show architecture** — "Errors flow from app → Loki → Grafana → Django → AI → email → dashboard"
2. **Open dashboard** — http://localhost:3001 — show stats and system health
3. **Trigger error** — click sidebar "Trigger Error" or visit http://localhost:5001/error
4. **Show Grafana** — Explore → error log line appeared
5. **Refresh dashboard** — new incident with AI suggestion
6. **Open incident detail** — full stack trace + Gemini explanation
7. **Check email** — HTML alert with link back to dashboard
8. *(Optional)* Show GitHub PR if configured

---

## API reference

| Method | Path | Description |
|--------|------|-------------|
| `GET` | `/api/health/` | Stack health check |
| `GET` | `/api/incidents/` | List all incidents |
| `GET` | `/api/incidents/{id}/` | Incident detail + pull request |
| `POST` | `/api/webhooks/grafana/` | Grafana alert webhook (entry point) |
| `GET` | `/admin/` | Django admin panel |

### Webhook response examples

**New incident with AI fix:**
```json
{
  "status": "fix_generated",
  "incident_id": 7,
  "explanation": "Division by zero in checkout...",
  "fix_summary": "Add zero-check validation",
  "provider": "gemini"
}
```

**Duplicate (same fingerprint):**
```json
{
  "status": "duplicate",
  "incident_id": 3,
  "message": "Incident already recorded for this fingerprint"
}
```

---

## Troubleshooting

### Grafana alert not reaching Django

- Check Grafana logs: `docker compose logs grafana`
- Confirm contact point URL is `http://django-api:8000/api/webhooks/grafana/`
- Both services must be on the same Docker network (they are via compose)

### AI returns 404 or timeout

- Use `gemini-flash-latest` (older model names may be deprecated)
- New Google keys use `AQ.*` format — ensure `x-goog-api-key` header is used (already handled in `ai_client.py`)
- Increase timeout if prompts are large

### Email not received

- Set `RESEND_ALERT_EMAIL` to your Resend account email when using `onboarding@resend.dev`
- Check Django logs: `docker compose logs django-api | grep -i email`
- Verify `/api/health/` shows `"resend_configured": true`

### Dashboard shows no incidents

- Confirm Django is running: http://localhost:8000/api/incidents/
- Check `dashboard/.env.local` has `API_URL=http://localhost:8000`
- Restart dashboard after env changes

### Port conflicts on Windows

- sample-app uses **5001** (5000 often blocked)
- dashboard uses **3001** (Grafana uses 3000)

### Loki "not ready" on startup

- Normal for first ~15 seconds after container start
- Wait and retry `/ready` endpoint

---

## Security notes for production

This project is configured for **demo convenience**, not production hardening:

- `CORS_ALLOW_ALL_ORIGINS=true`
- Grafana anonymous admin enabled
- SQLite database
- Secrets in `.env` file

Before production:

- Use Postgres, restrict CORS, add auth to dashboard and API
- Verify Resend domain, rotate all API keys
- Run Django with Gunicorn behind a reverse proxy
- Disable Grafana anonymous access

---

## License

Hackathon project — use and modify freely.
