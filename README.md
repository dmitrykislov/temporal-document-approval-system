# Document Approval Workflow

A human-in-the-loop document approval system using Temporal and FastAPI.

## Architecture

```
┌──────────────────────────────────────────────────────────────┐
│                     Temporal Server                           │
│                  (localhost:7233)                            │
│  ┌────────────────────────────────────────────────────────┐  │
│  │  Task Queue: doc-approval                              │  │
│  │  ┌──────────────────────────────────────────────────┐  │  │
│  │  │  DocumentApprovalWorkflow                        │  │  │
│  │  │  • Waits for ReviewerInput signal (30m timeout)  │  │  │
│  │  │  • Escalates if timeout                          │  │  │
│  │  │  • Executes record_approval_decision activity    │  │  │
│  │  └──────────────────────────────────────────────────┘  │  │
│  │  ┌──────────────────────────────────────────────────┐  │  │
│  │  │  Activity: record_approval_decision              │  │  │
│  │  │  (Persists decision to data/decisions.jsonl)     │  │  │
│  │  └──────────────────────────────────────────────────┘  │  │
│  └────────────────────────────────────────────────────────┘  │
└──────────────────────────────────────────────────────────────┘
         ▲                                          │
         │ Signal: submit_review(ReviewerInput)     │
         │                                          │ Activity result
         │                                          ▼
┌──────────────────────────────────────────────────────────────┐
│                    FastAPI UI                                 │
│                  (localhost:8090)                            │
│  GET  /              → HTML form + pending submissions list   │
│  POST /submissions   → Start workflow with SubmissionInput    │
│  POST /review/{id}   → Send ReviewerInput signal to workflow  │
└──────────────────────────────────────────────────────────────┘

┌──────────────────────────────────────────────────────────────┐
│                    Worker Process                             │
│  Connects to Temporal server, registers workflow & activities │
│  Executes tasks from doc-approval queue                       │
└──────────────────────────────────────────────────────────────┘
```

## Setup & Run

### Prerequisites
- Python 3.12+
- Temporal CLI installed (https://docs.temporal.io/cli/)

### Step-by-Step Instructions

1. **Install dependencies:**
   ```bash
   uv sync
   ```

2. **Start Temporal Server (Terminal 1):**
   ```bash
   temporal server start-dev
   ```
   Temporal UI will be available at http://localhost:8233

3. **Start Worker (Terminal 2):**
   ```bash
   python -m src.doc_approval.worker
   ```
   The worker will connect to localhost:7233 and register the workflow and activities.

4. **Start FastAPI UI (Terminal 3):**
   ```bash
   uvicorn src.ui:app --port 8090
   ```
   Open http://localhost:8090 in your browser.

## Human-in-the-Loop (HITL)

The workflow implements a human-in-the-loop approval process where a human reviewer must explicitly approve, reject, or escalate a document submission. The workflow waits for a reviewer signal sent via the UI. If no decision arrives within 30 minutes, the workflow automatically escalates the submission. Decisions are persisted to `data/decisions.jsonl` for audit.

### Signal Flow

1. **UI submits document**
   - User fills form (title, submitter, content) and clicks Submit
   - POST `/submissions` sends `SubmissionInput` to FastAPI
   - FastAPI calls `client.start_workflow(DocumentApprovalWorkflow.run, submission, id=workflow_id, task_queue='doc-approval')`
   - Temporal server creates a new workflow execution with a UUID

2. **Workflow waits for reviewer decision**
   - `DocumentApprovalWorkflow.run()` calls `workflow.wait_condition(lambda: self.review is not None, timeout=timedelta(minutes=30))`
   - Workflow blocks until either:
     - A `submit_review` signal arrives (reviewer decision), OR
     - 30 minutes elapse (auto-escalate)

3. **Reviewer submits decision via UI**
   - UI fetches pending workflows by querying Temporal: `client.list_workflows("ExecutionStatus = 'RUNNING'")`
   - Reviewer clicks Approve/Reject button, enters email, submits
   - POST `/review/{workflow_id}` sends `ReviewerInput(decision, reviewer)` to FastAPI

4. **Signal unblocks workflow**
   - FastAPI calls `handle.signal(DocumentApprovalWorkflow.submit_review, reviewer_input)`
   - Temporal delivers signal to the workflow execution
   - `submit_review` signal handler sets `self.review = reviewer_input`
   - `wait_condition()` detects `self.review is not None` and unblocks

5. **Activity records decision**
   - Workflow calls `workflow.execute_activity(record_approval_decision, submission, review, submission_id, ...)`
   - Activity writes decision record to `data/decisions.jsonl` (one JSON object per line)
   - Activity returns `ApprovalDecision` with submission_id, decision type, reviewer, and timestamp
   - Workflow completes and returns the decision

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

## Audit Findings

The following have been verified as **NOT present** in the codebase:

- **Temporal Cloud SDK calls**: Worker connects only to `localhost:7233` (dev server). No `temporal.cloud` imports or cloud-specific client configuration.
- **Database persistence**: Decisions persist exclusively to `data/decisions.jsonl` (append-only JSONL file). No SQLAlchemy, psycopg2, or other database imports.
- **Authentication & authorization**: No JWT, user tables, or auth middleware. No password hashing or session management.
- **LangChain, LangGraph, or LLM calls**: No language model integrations. Workflow is deterministic and rule-based.
- **Docker, docker-compose, or CI workflow files**: No containerization or automated deployment pipelines.
- **Multi-step chains**: Single signal (`submit_review`) ends workflow. No sequential approval chains or multi-reviewer workflows.

All code is type-checked with `mypy --strict` and linted with `ruff check`.
