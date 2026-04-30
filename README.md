# Document Approval Workflow — Temporal + FastAPI + React

[![CI](https://github.com/dmitrykislov/temporal-document-approval-system/actions/workflows/ci.yml/badge.svg)](https://github.com/dmitrykislov/temporal-document-approval-system/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Python 3.12](https://img.shields.io/badge/python-3.12-blue.svg)](https://www.python.org/)
[![React 18](https://img.shields.io/badge/react-18-blue.svg)](https://react.dev/)
[![Temporal 1.7](https://img.shields.io/badge/temporal-1.7-orange.svg)](https://temporal.io/)

A production-shaped Human-In-The-Loop document approval system. Documents are
submitted through a React UI, durably orchestrated by a Temporal workflow with
reminders and escalations, decisions arrive as signals from a reviewer, and an
idempotent SQLite audit log captures every outcome.

> **Suggested GitHub repo description**
> *Production-shaped HITL document approval: Temporal workflow with reminders + escalation, FastAPI JSON API, React + Tailwind UI, idempotent SQLite audit, fully dockerized.*
>
> **Suggested GitHub topics**
> `temporal` `python` `fastapi` `react` `typescript` `vite` `tailwindcss` `react-query` `radix-ui` `docker` `docker-compose` `human-in-the-loop` `hitl` `workflow-engine` `sqlite` `pytest` `vitest` `msw`

---

## Architecture

### Component view

```mermaid
flowchart LR
    user([User browser])

    subgraph DOCKER["docker compose stack"]
        subgraph FRONTEND["frontend container"]
            nginx["nginx<br/>:80 → host :3000<br/>serves React build<br/>proxies /api → ui"]
        end

        subgraph UI["ui container"]
            fastapi["FastAPI<br/>:8090<br/>lifespan-managed Temporal client"]
        end

        subgraph WORKER["worker container"]
            workerproc["Python worker<br/>polls task queue<br/>runs workflow + activities"]
        end

        subgraph TEMPORAL["temporal stack"]
            temporal["Temporal server<br/>:7233 gRPC"]
            temporalui["Temporal Web UI<br/>:8233"]
            postgres[("Postgres 16<br/>persistence")]
        end

        sqlite[("SQLite<br/>decisions.db<br/>app-data volume")]
    end

    user -->|http://localhost:3000| nginx
    nginx -->|/api/*| fastapi
    user -.->|http://localhost:8233| temporalui
    fastapi -->|start_workflow / signal / query / list| temporal
    workerproc -->|poll task queue| temporal
    temporal --- postgres
    temporalui --- temporal
    workerproc -->|writes audit row| sqlite
    fastapi -->|reads /decisions| sqlite
```

### HITL approval flow

```mermaid
sequenceDiagram
    actor Submitter
    participant React as React UI
    participant API as FastAPI
    participant T as Temporal
    participant W as Workflow
    participant A as Activity (record_decision)
    participant DB as SQLite

    Submitter->>React: Fill form, click Submit
    React->>API: POST /submissions {title, submitter, content}
    API->>T: start_workflow(deterministic id,<br/>REJECT_DUPLICATE, search attrs)
    T-->>API: workflow_id
    API-->>React: 200 {workflow_id}
    React-->>React: optimistic add to pending list

    Note over W,T: Worker picks up task,<br/>runs DocumentApprovalWorkflow

    W->>W: workflow.wait_condition(15 min)
    actor Reviewer
    Reviewer->>React: Click Review → Approve
    React->>API: POST /review/{wf_id} {decision, reviewer}
    API->>T: signal("submit_review", input)
    T->>W: signal handler sets self.review

    W->>W: upsert_search_attributes<br/>(SubmissionDecision)
    W->>A: execute_activity(record_decision,<br/>RetryPolicy(max=5))
    A->>DB: INSERT OR IGNORE (idempotent)
    A-->>W: ApprovalDecision
    W-->>T: workflow complete

    React-->>API: poll /pending (3s) and /decisions (5s)
    API-->>React: visibility now reflects truth

    Note over W: If no signal in 15 min,<br/>workflow runs reminder activity,<br/>waits another 15 min,<br/>then escalates with decision=ESCALATED
```

---

## Quickstart

```bash
git clone https://github.com/dmitrykislov/temporal-document-approval-system.git
cd temporal-document-approval-system
cp .env.example .env       # optional; defaults work as-is
./run.sh up -d             # build + start, then verify health
```

When the script reports ready, open:

| URL | What |
|---|---|
| http://localhost:3000 | The React app |
| http://localhost:8090/docs | FastAPI Swagger UI |
| http://localhost:8233 | Temporal Web UI |

`./run.sh` is a thin wrapper over `docker compose`. See `./run.sh help` for
all subcommands (`up`, `down`, `ps`, `logs`, `test`, `verify`).

### Local Python (no Docker)

```bash
uv sync --extra dev
temporal server start-dev               # terminal 1
python -m src.doc_approval.worker       # terminal 2
uvicorn src.ui:app --port 8090          # terminal 3
cd frontend && npm install && npm run dev   # terminal 4 → :5173 (Vite dev)
```

---

## Configuration

All configuration is environment-driven. The defaults in `docker-compose.yml`
are dev-only; copy `.env.example` to `.env` to override.

| Variable | Default | Used by | Purpose |
|---|---|---|---|
| `TEMPORAL_TARGET` | `temporal:7233` (Docker) / `localhost:7233` (local) | worker, ui | Temporal frontend gRPC endpoint |
| `TEMPORAL_NAMESPACE` | `default` | worker, ui | Temporal namespace |
| `TEMPORAL_TASK_QUEUE` | `doc-approval` | worker, ui | Workflow & activity task queue |
| `DOC_APPROVAL_DATA_DIR` | `/app/data` (Docker) / `./data` (local) | worker, ui | Where the SQLite audit DB lives |
| `CORS_ORIGINS` | `http://localhost:3000,http://localhost:5173` | ui | Origins allowed by FastAPI's CORS middleware |
| `POSTGRES_USER` | `temporal` | postgres, temporal | Postgres user for Temporal's persistence |
| `POSTGRES_PASSWORD` | `temporal` | postgres, temporal | Postgres password |
| `POSTGRES_DB` | `temporal` | postgres | Postgres database |
| `VITE_API_BASE` | `/api` | frontend (build) | Where the SPA looks for the API |
| `window.__CONFIG__.apiBase` | unset | frontend (runtime) | Optional runtime override (lets one image hit different APIs) |

---

## Repository layout

```
.
├── .github/workflows/ci.yml          # Lint + type-check + tests + build on PR/push
├── .env.example                       # Copy to .env to override defaults
├── docker-compose.yml                 # 6-service stack: postgres, temporal, temporal-ui, worker, ui, frontend
├── Dockerfile                         # Python image (worker + ui)
├── README.md
├── LICENSE                            # MIT
├── run.sh                             # ./run.sh up -d / down / ps / logs / test / verify
├── pyproject.toml / uv.lock           # Python deps (managed by uv)
├── mypy.ini / ruff.toml               # Python lint + type config
│
├── src/
│   ├── models.py                      # Pydantic v2 models (boundary validation)
│   ├── ui.py                          # FastAPI: /pending, /submissions, /review, /status, /decisions, /terminate, /healthz
│   └── doc_approval/
│       ├── workflow.py                # Temporal workflow (wait_condition, reminder, escalation, query, search-attr upsert)
│       ├── activities.py              # @activity.defn — record_decision (idempotent SQLite), send_reminder
│       ├── worker.py                  # Worker entrypoint with --check; SIGINT/SIGTERM graceful shutdown
│       ├── audit.py                   # SQLite schema + INSERT OR IGNORE on submission_id
│       ├── config.py                  # Env-driven config (TEMPORAL_TARGET, DATA_DIR, search attr keys)
│       ├── converter.py               # Custom PydanticJSONPayloadConverter for Temporal payloads
│       └── search_attrs.py            # Idempotent registration of SubmissionSubmitter/Title/Decision
│
├── tests/                             # Backend tests (pytest)
│   ├── conftest.py                    # Routes audit DB to a tmpdir before src.* imports
│   ├── test_models.py                 # Pydantic round-trip + validation
│   ├── test_audit.py                  # SQLite idempotency + ordering
│   ├── test_converter.py              # Round-trips Pydantic + str-Enum through Temporal converter
│   ├── test_activities.py             # ActivityEnvironment direct-calls
│   ├── test_workflow.py               # Live-Temporal integration (skips when no server reachable)
│   ├── test_ui.py                     # FastAPI TestClient with mocked Temporal client
│   ├── test_search_attrs.py           # ALREADY_EXISTS swallow + RPCError propagation
│   ├── test_config.py                 # Env-driven overrides
│   └── test_worker_check.py           # Subprocess `python -m src.doc_approval.worker --check`
│
├── frontend/
│   ├── Dockerfile                     # Multi-stage: Node build → nginx
│   ├── nginx.conf                     # SPA fallback + /api → ui:8090 proxy
│   ├── package.json / package-lock.json
│   ├── tsconfig.json / vite.config.ts / tailwind.config.ts / postcss.config.js
│   ├── index.html
│   └── src/
│       ├── main.tsx, App.tsx          # Router shell with Submissions / History tabs
│       ├── api.ts                     # fetch wrapper + ApiError; runtime + build-time API base resolution
│       ├── types.ts                   # Shared zod schemas + TS interfaces
│       ├── styles.css                 # Tailwind directives + design tokens
│       ├── pages/
│       │   ├── SubmissionsPage.tsx    # Optimistic submit/review/terminate; 3s pending poll
│       │   └── HistoryPage.tsx        # Decision audit list, 5s poll
│       ├── components/
│       │   ├── SubmissionForm.tsx     # react-hook-form + zod (forwardRef'd Field/TextArea)
│       │   ├── PendingList.tsx        # Title-prominent rows, orphan badge, terminate
│       │   ├── ReviewModal.tsx        # Radix Dialog (focus trap + restore + Escape)
│       │   ├── Toast.tsx              # Hover-pause, manual dismiss, crypto.randomUUID
│       │   ├── CopyableId.tsx         # Click-to-copy workflow ID with checkmark feedback
│       │   └── ErrorFallback.tsx      # react-error-boundary fallback
│       └── __tests__/                 # Vitest + React Testing Library + MSW
│
└── docker/
    └── temporal/dynamicconfig.yaml    # Search-attribute cache refresh + maxIDLength
```

---

## API reference

All responses are JSON. Errors return `{ "detail": "..." }`. Pydantic
validation errors return HTTP 422 with structured detail.

| Method | Path                       | Body / Query                                  | Returns                                | Notes |
|--------|----------------------------|-----------------------------------------------|----------------------------------------|-------|
| GET    | `/healthz`                 | —                                             | `{status, temporal_ready}`             | |
| GET    | `/pending`                 | `?include_untitled=false` (default)           | `[PendingSubmission]`                  | Filters out workflows without title/submitter search attrs (legacy/test pollution) by default |
| POST   | `/submissions`             | `{title, submitter, content}`                 | `{workflow_id}`                        | Deterministic id `approval-<safe-submitter>-<sha256[:16]>`; **409** on duplicate (`REJECT_DUPLICATE` policy) |
| POST   | `/review/{wf_id}`          | `{decision, reviewer?}`                       | `{status, workflow_id}`                | Sends `submit_review` signal; **404** if workflow missing |
| GET    | `/status/{wf_id}`          | —                                             | `SubmissionStatus`                     | Calls workflow `status` query |
| GET    | `/decisions`               | `?limit=100`                                  | `[DecisionRecord]`                     | Reads SQLite audit log, newest first |
| POST   | `/terminate/{wf_id}`       | —                                             | `{status, workflow_id}`                | Admin/cleanup; **404** if missing |

---

## Temporal correctness highlights

- **Determinism**: workflow code has zero `time.sleep`, `random`, or HTTP. All non-determinism (file I/O, timestamps inside the activity body) lives in `@activity.defn` functions.
- **Activity timeouts**: every `execute_activity` sets `start_to_close_timeout`.
- **RetryPolicy** with `non_retryable_error_types=[ValueError, TypeError, PermissionError]` on the `record_approval_decision` activity.
- **Idempotent activity**: `INSERT OR IGNORE` on `submission_id` PK — retries are safe.
- **Signal guard**: first `submit_review` wins; subsequent signals are logged and ignored.
- **Versioning**: the two-window reminder timer is gated by `workflow.patched("reminder-timer-v1")`, so workflows started before the patch keep their original single-30-min behaviour deterministically.
- **Search attributes**: `SubmissionSubmitter`, `SubmissionTitle`, `SubmissionDecision` registered idempotently on worker startup; UI uses them to render `/pending` without scanning histories.
- **Workflow ID dedup**: `WorkflowIDReusePolicy.REJECT_DUPLICATE` + deterministic id from `(submitter, title)`.
- **Sandbox-aware imports**: activity / config / model imports inside the workflow module are wrapped in `workflow.unsafe.imports_passed_through()`.
- **Pydantic payloads**: custom `PydanticJSONPayloadConverter` ensures str-Enum values round-trip cleanly (Temporal's default JSON converter would iterate them character-by-character on the way back).
- **Lifespan-managed Temporal client**: FastAPI opens one gRPC connection at startup; no per-request reconnects.
- **Graceful worker shutdown**: SIGINT/SIGTERM handlers set an `asyncio.Event`; the worker drains in-flight activities via `async with worker:`.

---

## Testing

```bash
# Backend (46 tests; 5 workflow integration tests run when a Temporal server
# is reachable, otherwise they skip cleanly):
.venv/bin/python -m pytest tests/ -q
# or, with the docker stack up:
./run.sh test

# Frontend (39 tests via Vitest + React Testing Library + MSW):
cd frontend && npm test
```

CI runs ruff, mypy, pytest, tsc, vitest and `vite build` on every push and PR.

---

## Eventual-consistency note

Temporal's visibility store is asynchronously indexed: a newly started or
completed workflow may take 0.5–2s to appear or disappear from
`list_workflows()`. The React app handles this with **optimistic mutations**
plus a **delayed re-invalidation** so the UI feels instant while still
converging on the server's eventual truth.

---

## License

[MIT](LICENSE).
