# Document Approval Workflow — Temporal + FastAPI + React

[![CI](https://github.com/transaero/temporal-document-approval-system/actions/workflows/ci.yml/badge.svg)](https://github.com/transaero/temporal-document-approval-system/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Python 3.12](https://img.shields.io/badge/python-3.12-blue.svg)](https://www.python.org/)
[![React 18](https://img.shields.io/badge/react-18-blue.svg)](https://react.dev/)
[![Temporal 1.7](https://img.shields.io/badge/temporal-1.7-orange.svg)](https://temporal.io/)

A production-shaped Human-In-The-Loop approval system. Documents are submitted
through a React UI, durably orchestrated by a Temporal workflow with reminders,
escalations, idempotent audit storage, and signal-driven decisions, then served
through a FastAPI JSON API.

## Architecture

```
┌──────────────┐    HTTP/JSON    ┌──────────────┐    gRPC     ┌──────────────┐
│  React UI    │ ───────────────▶│  FastAPI     │────────────▶│  Temporal    │
│  (nginx/3000)│                 │  (uvicorn/   │             │  (auto-setup │
│              │◀─── /api proxy ─│   8090)      │◀────────────│   :7233)     │
└──────────────┘                 └──────┬───────┘             └──────┬───────┘
                                        │                            │
                                        │ search_attributes /        │ schedule
                                        │ start / signal / query     │ workflow
                                        ▼                            ▼
                                 ┌──────────────┐    polls    ┌──────────────┐
                                 │   SQLite     │◀────────────│  Worker      │
                                 │ decisions.db │   activity  │  (Python)    │
                                 └──────────────┘  writes     └──────────────┘
                                                                     │
                                                              ┌──────────────┐
                                                              │  Postgres    │
                                                              │  (Temporal   │
                                                              │   persist.)  │
                                                              └──────────────┘
```

**Service map** (all in `docker-compose.yml`):

| Service        | Image                          | Port    | Purpose                                  |
|----------------|--------------------------------|---------|------------------------------------------|
| `postgres`     | `postgres:16-alpine`           | —       | Persistent store for Temporal            |
| `temporal`     | `temporalio/auto-setup:1.24.2` | 7233    | Temporal frontend (gRPC)                 |
| `temporal-ui`  | `temporalio/ui:2.27.2`         | 8233    | Web UI for inspecting workflows          |
| `worker`       | `doc-approval-app:latest`      | —       | Polls `doc-approval` task queue          |
| `ui`           | `doc-approval-app:latest`      | 8090    | FastAPI JSON API                         |
| `frontend`     | `doc-approval-frontend:latest` | 3000    | React app (nginx, proxies `/api → ui`)   |

## Run

One script handles build, start, verify, logs, and tests:

```bash
./run.sh              # build + start (foreground logs, Ctrl-C to stop)
./run.sh up -d        # build + start detached, then health-check all endpoints
./run.sh ps           # show container status
./run.sh logs ui      # tail one service's logs (or all if no arg)
./run.sh test         # run backend + frontend test suites against the running stack
./run.sh down         # stop and remove containers (volumes preserved)
./run.sh down -v      # stop and wipe volumes (Postgres + audit DB)
./run.sh help         # show all commands
```

Endpoints once `./run.sh up -d` reports ready:
- **App:**           http://localhost:3000
- **API docs:**      http://localhost:8090/docs
- **Temporal UI:**   http://localhost:8233

The script wraps `docker compose` — running plain `docker compose up --build`
also works if you prefer.

### Local Python (no Docker)

```bash
uv sync --extra dev
temporal server start-dev               # terminal 1
python -m src.doc_approval.worker       # terminal 2
uvicorn src.ui:app --port 8090          # terminal 3
cd frontend && npm install && npm run dev   # terminal 4 — opens :3000
```

## API

All endpoints are JSON. Errors return `{ "detail": "..." }`.

| Method | Path                  | Body                             | Returns                          |
|--------|-----------------------|----------------------------------|----------------------------------|
| GET    | `/healthz`            | —                                | `{status, temporal_ready}`       |
| GET    | `/pending`            | —                                | `[{workflow_id, title, ...}]`    |
| POST   | `/submissions`        | `{title, submitter, content}`    | `{workflow_id}`                  |
| POST   | `/review/{wf_id}`     | `{decision, reviewer?}`          | `{status, workflow_id}`          |
| GET    | `/status/{wf_id}`     | —                                | `SubmissionStatus`               |

## How HITL works

1. **Submit** — `POST /submissions` starts `DocumentApprovalWorkflow` with a
   deterministic ID `approval-<submitter>-<sha256[:16]>` and
   `WorkflowIDReusePolicy.REJECT_DUPLICATE`. Custom search attributes
   (`SubmissionSubmitter`, `SubmissionTitle`) are tagged at start.
2. **Wait** — the workflow blocks on `wait_condition` for 15 minutes.
3. **Reminder** — if no decision arrives, a `send_reminder` activity logs a
   reminder and the workflow waits another 15 minutes. The two-window timer is
   gated by `workflow.patched("reminder-timer-v1")` so workflows already in
   flight under the previous (single-window) behaviour stay deterministic.
4. **Signal** — the UI calls `POST /review/{wf_id}` which sends a
   `submit_review` signal carrying a `ReviewerInput`. A double-signal guard
   ensures the first decision wins.
5. **Record** — the `record_approval_decision` activity writes a row into
   SQLite (`decisions.db`) with `INSERT OR IGNORE` keyed on `submission_id`, so
   retries are idempotent. The workflow then `upsert_search_attributes` with
   `SubmissionDecision` and returns the `ApprovalDecision`.
6. **Escalate** — if no decision arrives within 30 minutes total, the workflow
   self-decides as `ESCALATED` rather than failing.

## Tests

```bash
# Backend (33 unit + 5 integration)
.venv/bin/python -m pytest tests/

# Frontend (25 component + integration tests)
cd frontend && npm test
```

Backend test layout:
- `test_models.py` — Pydantic round-trips and validation
- `test_audit.py` — SQLite idempotency
- `test_converter.py` — Pydantic JSON payload converter
- `test_activities.py` — `ActivityEnvironment` direct calls
- `test_workflow.py` — runs against a live Temporal server with monkeypatched
  short timeouts; skipped when no server is reachable
- `test_ui.py` — FastAPI `TestClient` with mocked Temporal client
- `test_search_attrs.py` — `ALREADY_EXISTS` swallow + propagation
- `test_config.py` — env-driven overrides
- `test_worker_check.py` — `python -m src.doc_approval.worker --check`

Frontend test layout:
- `SubmissionForm.test.tsx` — validation, submit, disabled state
- `PendingList.test.tsx` — empty/loading/populated states, refresh, review
- `ReviewModal.test.tsx` — three decisions, cancel, escape key
- `Toast.test.tsx` — render and auto-dismiss
- `api.test.ts` — fetch wrapping and error flattening
- `App.test.tsx` — end-to-end submit + review flows with mocked fetch

## Environment variables

| Variable                  | Default              | Used by      |
|---------------------------|----------------------|--------------|
| `TEMPORAL_TARGET`         | `localhost:7233`     | worker, ui   |
| `TEMPORAL_NAMESPACE`      | `default`            | worker, ui   |
| `TEMPORAL_TASK_QUEUE`     | `doc-approval`       | worker, ui   |
| `DOC_APPROVAL_DATA_DIR`   | `./data`             | activities   |
| `CORS_ORIGINS`            | `http://localhost:3000,http://localhost:5173` | ui |
| `VITE_API_BASE`           | `/api`               | frontend     |
