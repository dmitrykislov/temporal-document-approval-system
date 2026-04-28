# Document Approval Workflow

A human-in-the-loop document approval system using Temporal and FastAPI.

## Architecture

```
┌─────────────┐
│   FastAPI   │  (UI: submit docs, review decisions)
│     UI      │
└──────┬──────┘
       │ HTTP
       ▼
┌─────────────────────────────────────┐
│   Temporal Workflow Orchestration    │
├─────────────────────────────────────┤
│ ApprovalWorkflow                    │
│  • Waits for signal (30m timeout)   │
│  • Escalates if timeout             │
│  • Executes record_approval_decision│
└──────┬──────────────────────────────┘
       │ Activity
       ▼
┌─────────────────────────────────────┐
│   Activity: record_approval_decision │
│   (Persists decision to data/       │
│    decisions.jsonl)                 │
└─────────────────────────────────────┘

┌─────────────────────────────────────┐
│   Worker (Task Queue: doc-approval) │
│   Registers workflow & activities   │
└─────────────────────────────────────┘
```

## Setup & Run

1. **Install dependencies:**
   ```bash
   uv sync
   ```

2. **Start Temporal Server:**
   ```bash
   temporal server start-dev
   ```

3. **Start Worker (new terminal):**
   ```bash
   python -m src.worker
   ```

4. **Start UI (new terminal):**
   ```bash
   uvicorn src.ui:app --reload
   ```
   Open http://localhost:8000

## Human-in-the-Loop (HITL)

The workflow waits for a reviewer signal via the UI. Reviewers submit approval/rejection decisions, which trigger the `submit_review` signal. If no decision arrives within 30 minutes, the workflow automatically escalates the submission. Decisions are persisted to `data/decisions.jsonl` for audit.

## Scope

- ✓ Temporal workflow orchestration with signal-based approval
- ✓ FastAPI UI for submission and review
- ✓ Activity-based decision recording
- ✗ Authentication, authorization, email notifications (out of scope)
