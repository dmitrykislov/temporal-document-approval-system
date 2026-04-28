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

### Signal Flow

1. **UI submits document** → POST `/submissions` starts a new workflow with a UUID
2. **Workflow waits** → `DocumentApprovalWorkflow.run()` calls `workflow.wait_condition()` for 30 minutes
3. **Reviewer decides** → UI fetches pending workflows (queries Temporal, not a local dict) and sends decision via POST `/review/{workflow_id}`
4. **Signal triggers activity** → `submit_review` signal sets `self.review`, condition unblocks, activity executes
5. **Decision recorded** → `record_approval_decision` writes to `data/decisions.jsonl` (JSONL format, one decision per line)

## Implementation Notes

### Pending Submissions

The UI displays pending submissions by querying Temporal's workflow list (`c.list_workflows("ExecutionStatus = 'RUNNING'")`) in `get_pending_submissions()`. This is not a local in-memory dict—it queries the Temporal server for live workflow state. The list is fetched on each page load.

### Decision Persistence

Approval decisions are recorded in `data/decisions.jsonl` by the `record_approval_decision` activity. Each line is a JSON object containing submission metadata, decision type, reviewer, and timestamp. The file is created automatically if it does not exist.

## Scope

- ✓ Temporal workflow orchestration with signal-based approval
- ✓ FastAPI UI for submission and review
- ✓ Activity-based decision recording
- ✗ Authentication, authorization, email notifications (out of scope)
