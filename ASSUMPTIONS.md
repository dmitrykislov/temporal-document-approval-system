# ASSUMPTIONS — audited 2026-04-29

Every assumption flagged during the original pipeline runs has been re-verified
against the current code. The legacy auto-generated log (now superseded) is
preserved at the bottom for traceability.

Status legend:
- **VALID** — assumption is still true in the current implementation.
- **SUPERSEDED** — implementation evolved past the assumption; the new
  behaviour is captured below.
- **INVALID** — assumption was wrong from the start; corrected.

---

## Architecture and runtime

| # | Assumption | Status | Notes |
|---|------------|--------|-------|
| 1 | Temporal Python SDK 1.7+ available; dev server on `localhost:7233` | **VALID** | `pyproject.toml` pins `temporalio==1.7.0`. Default target is `localhost:7233`; overridable via `TEMPORAL_TARGET`. |
| 2 | Single worker process is sufficient | **SUPERSEDED** | Compose runs one worker, but the architecture is not single-server-bound. Search attributes drive `/pending` instead of an in-memory dict, so additional workers/UIs are safe. |
| 3 | `temporal server start-dev` is the only way to run Temporal locally | **SUPERSEDED** | Replaced by `docker compose up` (postgres + auto-setup + UI + worker + ui + frontend). Local CLI flow still documented as Option B. |
| 4 | Project uses `uv` as package manager | **VALID** | Verified: `.venv` populated by `uv sync --extra dev`. |
| 5 | Python 3.10+ required | **SUPERSEDED** | Bumped to **Python 3.12** (`pyproject.toml: requires-python = ">=3.12"`). Docker base image is `python:3.12-slim`. |

## Domain model

| # | Assumption | Status | Notes |
|---|------------|--------|-------|
| 6 | `SubmissionInput`, `ReviewerInput`, `ApprovalDecision` are dataclasses | **SUPERSEDED** | All migrated to **Pydantic v2 `BaseModel`** in `src/models.py` for boundary validation; round-tripped via custom `PydanticJSONPayloadConverter`. |
| 7 | `SubmissionInput` fields: title, submitter, content (all `str`) | **VALID** | Plus `min_length`/`max_length` Pydantic validators. |
| 8 | `ApprovalDecision` fields: submission_id, decision, reviewer (`str|None`), recorded_at (ISO8601) | **VALID** | Identical schema. |
| 9 | `ReviewerInput.decision` is `Literal['APPROVED','REJECTED']` and reviewer is required | **INVALID → CORRECTED** | Decision now uses `DecisionType` Enum allowing `APPROVED|REJECTED|ESCALATED`; `reviewer` is `str | None` (optional in API and tests). |
| 10 | `recorded_at` comes from `workflow.now()` (deterministic) | **VALID** | `workflow.now().isoformat()` is computed in the workflow and passed into the activity as a parameter — deterministic on retries. |

## Persistence

| # | Assumption | Status | Notes |
|---|------------|--------|-------|
| 11 | Decisions persist to `data/decisions.jsonl` (append-only JSON Lines) | **SUPERSEDED** | Replaced by SQLite at `data/decisions.db` with `INSERT OR IGNORE` keyed on `submission_id` for **idempotent retries**. Schema in `src/doc_approval/audit.py`. |
| 12 | `data/` is created automatically on first write | **VALID** | `_connect()` calls `db_path.parent.mkdir(parents=True, exist_ok=True)`. |
| 13 | Append operation is atomic for a single-threaded worker | **SUPERSEDED** | SQLite `INSERT OR IGNORE` provides atomicity AND idempotency. Concurrent workers are safe. |
| 14 | File-level locking required for concurrent writes (`fcntl.flock`) | **INVALID** | Not needed — SQLite handles concurrency. |
| 15 | I/O errors propagate to the workflow without recovery | **SUPERSEDED** | Activity has `RetryPolicy(maximum_attempts=5)` with `non_retryable_error_types=[ValueError, TypeError, PermissionError]`. Transient failures retry; bad input fails fast. |

## Workflow semantics

| # | Assumption | Status | Notes |
|---|------------|--------|-------|
| 16 | Single 30-minute timeout from workflow start; `wait_condition` blocks until signal | **SUPERSEDED** | Replaced by **15min wait → reminder activity → 15min wait → escalate** (`src/doc_approval/workflow.py:_wait_for_review`). The two-phase timer is gated by `workflow.patched("reminder-timer-v1")` so in-flight workflows from before the patch keep the original single-window behaviour deterministically. |
| 17 | `wait_condition` timeout raises `ApplicationError` | **INVALID → FIXED** | Actually raises `asyncio.TimeoutError`. The pre-fix code's `except ApplicationError:` would never have fired. |
| 18 | On timeout → `decision=ESCALATED, reviewer=None`, recorded same as a real review | **VALID** | Workflow returns `ReviewerInput(decision=ESCALATED, reviewer=None)`; activity persists identically. |
| 19 | One signal handler (`submit_review`) is sufficient; subsequent signals are ignored | **VALID** | Implemented with explicit guard: `if self.review is None:`. Tested in `test_workflow_double_signal_first_decision_wins`. |
| 20 | Workflow code is fully deterministic (no `requests.get`, `random`, `time.sleep`) | **VALID** | All non-determinism lives in activities; workflow imports of activities/config use `workflow.unsafe.imports_passed_through()`. Mypy + ruff (`UP`, `B`, `SIM`, `PERF`) gate this. |
| 21 | Determinism enforcement applies only to workflow code, not activities | **VALID** | Activities use `datetime`, `sqlite3`, `logging` freely — they're idempotent at the storage layer. |

## API and UI

| # | Assumption | Status | Notes |
|---|------------|--------|-------|
| 22 | Pending submissions tracked in module-level dict in `ui.py`; resets on restart | **SUPERSEDED** | Replaced by **Temporal search attributes** (`SubmissionSubmitter`, `SubmissionTitle`, `SubmissionDecision`). `/pending` filters `ExecutionStatus = 'Running'` against the visibility store. Survives UI restarts; horizontally scalable. |
| 23 | HTML page server-rendered with f-string / Jinja2; no JavaScript framework | **SUPERSEDED** | Replaced by **React 18 + TypeScript SPA** at `frontend/`, served by nginx (`:3000`), proxying `/api → ui:8090`. FastAPI is now a pure JSON API. |
| 24 | Auto-refresh decision deferred / manual refresh OK | **SUPERSEDED** | React app polls `/pending` every 8 seconds (`App.tsx`), with a manual Refresh button. |
| 25 | Reviewer name is free-text in signal payload | **VALID** | `ReviewerInput.reviewer: str | None`. UI form labels it "reviewer email" and validates client-side, but the schema accepts any string. |
| 26 | No authentication, JWT, sessions | **VALID** | Showcase scope. CORS is restricted to `http://localhost:3000,http://localhost:5173` by default. |
| 27 | Lazy Temporal client initialization in FastAPI (created on first request) | **SUPERSEDED** | Replaced by **FastAPI `lifespan` context manager** that connects once on startup and stores the client in `app.state.temporal_client`. Per-request reconnects are gone. |
| 28 | UI rendering does not need Jinja2 auto-escaping | **VALID for SPA** | React escapes by default; the legacy server-rendered approach used `html.escape()`. |
| 29 | UI uses `client.list_workflows()` (REQ-003) | **VALID** | Async iterator over visibility query. Was previously asserted unavailable in some legacy notes — that was wrong; SDK 1.7 supports it. |
| 30 | Duplicate submission prevention | **NEW** | Workflow ID is deterministic: `approval-<safe_submitter>-<sha256[:16]>`. `id_reuse_policy=REJECT_DUPLICATE`. UI returns **HTTP 409** on `WorkflowAlreadyStartedError` (also handles the lower-level `RPCError(ALREADY_EXISTS)` for safety). |

## Worker behaviour

| # | Assumption | Status | Notes |
|---|------------|--------|-------|
| 31 | `worker.py --check` validates registration without connecting | **VALID** | Prints workflow + activity names and exits 0. Tested in `test_worker_check.py`. |
| 32 | Worker shuts down via Ctrl-C ungracefully | **SUPERSEDED** | Worker registers SIGINT/SIGTERM handlers that set an `asyncio.Event`; the worker exits the `async with worker:` block to drain in-flight activities. Compose `down` is now clean. |

## Testing

| # | Assumption | Status | Notes |
|---|------------|--------|-------|
| 33 | All workflow tests use `WorkflowEnvironment.start_time_skipping()` | **SUPERSEDED** | `start_time_skipping` requires downloading the Java test server; in this environment it hung. Replaced by **live Temporal** (the dockerized server) + `monkeypatch.setattr(workflow_module, "REMINDER_AFTER", timedelta(seconds=1))` for fast tests. The test fixture skips cleanly when no server is reachable. |
| 34 | Each workflow test gets its own `WorkflowEnvironment` fixture | **SUPERSEDED** | Each test instantiates a per-test in-process `Worker` on a unique `q-<hex>` task queue, isolating from the dockerized worker. |
| 35 | UI tests use `FastAPI TestClient` + dependency override of `Client.connect` | **SUPERSEDED** | Cleaner: tests set `app.state.temporal_client` directly to a `MagicMock` and bypass lifespan. The `get_temporal_client()` dependency reads from `app.state`, so the test mock is honoured. |
| 36 | `test_ui_endpoints.py` verifies HTML structure | **SUPERSEDED** | UI is JSON-only. Frontend has its own RTL test suite (`frontend/src/__tests__/`). |
| 37 | Workflow sandbox uses standard runner | **SUPERSEDED for tests** | The in-process test worker uses `UnsandboxedWorkflowRunner()` so monkeypatched module-level constants (`REMINDER_AFTER`, etc.) take effect. Production worker keeps the default sandbox for safety. |

## Out-of-scope items (still out of scope)

- Multi-step approval chains (sequential reviewers, quorum)
- Authentication, identity, multi-tenancy
- File/S3 attachments, content versioning
- Distributed worker tracing or metrics export
- Production deployment manifests beyond docker-compose

---

## Pre-push checklist (verified 2026-04-29)

- [x] `ruff check src tests` — clean
- [x] `mypy src` — clean (12 source files, no errors)
- [x] `pytest tests/` against live Temporal — **39 passed** in 3 s
- [x] `vitest run` — **25 passed** in 2 s
- [x] `tsc -b` (frontend) — clean
- [x] `vite build` — 150 KB JS, 4 KB CSS, no warnings
- [x] `docker compose config` — valid
- [x] `docker compose up -d --build` — all 6 services healthy
- [x] End-to-end: submit → list → review → status → 409 on duplicate, all working in browser at `http://localhost:3000`

## Known follow-ups (non-blocking for push)

1. **Dict-based `upsert_search_attributes` is deprecated** in temporalio 1.7. Migrate to `TypedSearchAttributes` / `TypedSearchAttributeKey` to silence the warning and future-proof. Five `DeprecationWarning`s per test run today.
2. **No metrics or tracing exported.** Adding OpenTelemetry on the Worker (`Runtime(telemetry=...)` since SDK 1.4) would surface workflow latency / activity error rate.
3. **`/status` query path swallows non-NOT_FOUND `RPCError`s with `raise`** — reasonable, but a 5xx here might mask Temporal cluster issues. Consider a structured 502 with the underlying message.
4. **Reviewer identity is unauthenticated.** For a real deployment, gate `/review` with at least an HMAC-signed link or session.
5. **`SubmissionInput.content`** has no upper bound. A malicious 10 MB body still goes onto the workflow's history. Add `max_length` (Temporal's per-payload limit is 2 MB; per-history limit is 50 MB).
6. **`docker-compose.yml`** uses `temporalio/auto-setup` which is intended for development. For production, separate `temporal-server` + a one-shot `temporal-admin-tools` schema-init job.
7. **No CI workflow file.** A `.github/workflows/test.yml` running ruff + mypy + pytest + vitest would protect main.

## Temporal correctness — final assessment

| Concern | Status |
|---------|--------|
| Workflow determinism (no `random`, `time.sleep`, `requests`) | ✅ |
| Activity timeouts set (`start_to_close_timeout`) | ✅ on both `record_approval_decision` (30 s) and `send_reminder` (10 s) |
| Retry policy with non-retryable types | ✅ `RetryPolicy(maximum_attempts=5, non_retryable_error_types=[…])` |
| Idempotent activity (replay-safe) | ✅ `INSERT OR IGNORE` on `submission_id` PK |
| Signal handler is non-blocking | ✅ Sets a flag; `wait_condition` unblocks |
| Double-signal protection | ✅ first-write-wins guard + `wait_condition` already returned |
| Query handler returns deterministic snapshot | ✅ `SubmissionStatus` model |
| Search attributes registered + upserted | ✅ `ensure_registered` swallows `ALREADY_EXISTS`; workflow upserts `SubmissionDecision` after review |
| Workflow versioning for behaviour change | ✅ `workflow.patched("reminder-timer-v1")` gates the new two-phase timer |
| Workflow IDs are deterministic + dedup-safe | ✅ `WorkflowIDReusePolicy.REJECT_DUPLICATE` |
| Listing pending workflows uses visibility correctly | ✅ `WorkflowType=… AND ExecutionStatus='Running'` |
| Lifespan-managed Temporal client (no per-request reconnect) | ✅ |
| Worker graceful shutdown | ✅ SIGINT/SIGTERM → `asyncio.Event` → `async with worker:` drain |
| Sandbox-friendly imports of activity/config inside workflow module | ✅ `workflow.unsafe.imports_passed_through()` |
| Pydantic models round-trip through Temporal payloads | ✅ Custom `PydanticJSONPayloadConverter` (preserves `str`-Enum) |

**Verdict: Temporal usage is correct and idiomatic for SDK 1.7.** The only outstanding bookkeeping item is the deprecation warning above (#1 in follow-ups).

---

## Legacy auto-generated entries (preserved for audit trail)

The original pipeline-run log of assumptions and clarifications has been
collapsed into the audited table above. The verbatim originals were heavily
duplicated and many were [RESOLVED] with answers that were copy-pasted across
question slots. They have been removed from this file to keep it readable.
The full original log is preserved in git history (see `git log -- ASSUMPTIONS.md`).
