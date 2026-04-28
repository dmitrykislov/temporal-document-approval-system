# Document Approval Workflow with Temporal and FastAPI

## Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                     Temporal Server                          │
│                   (localhost:7233)                           │
│  ┌──────────────────────────────────────────────────────┐  │
│  │              Task Queue: doc-approval                │  │
│  └──────────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────────┘
         ▲                                          ▲
         │                                          │
         │ Workflow Execution                       │ Signal: submit_review
         │                                          │
┌────────┴──────────────────────────────────────────┴──────────┐
│                    Worker Process                             │
│  ┌──────────────────────────────────────────────────────┐   │
│  │  DocumentApprovalWorkflow                            │   │
│  │  - Waits for signal (30-min timeout)                │   │
│  │  - Executes record_approval_decision activity       │   │
│  └──────────────────────────────────────────────────────┘   │
└────────────────────────────────────────────────────────────────┘
         ▲
         │ HTTP (start workflow, send signal)
         │
┌────────┴──────────────────────────────────────────────────────┐
│              FastAPI UI Server (port 8090)                    │
│  GET  /              → HTML form + pending submissions        │
│  GET  /pending       → JSON array of workflow IDs            │
│  POST /submissions   → Start workflow, return workflow_id     │
│  POST /review/{wf}   → Send signal with approval decision    │
└────────────────────────────────────────────────────────────────┘
```

## Run Instructions

### Prerequisites
- Python 3.12+
- `uv` package manager
- Temporal CLI (for local server)

### Step 1: Install Dependencies
```bash
uv sync
```

### Step 2: Start Temporal Server
```bash
temporal server start-dev
```
This starts the Temporal server on `localhost:7233` with the Web UI on `localhost:8233`.

### Step 3: Start the Worker
In a new terminal:
```bash
python -m src.doc_approval.worker
```
The worker polls the `doc-approval` task queue and executes workflows and activities.

### Step 4: Start the FastAPI UI
In another new terminal:
```bash
uvicorn src.ui:app --port 8090
```
Open http://localhost:8090 in your browser to submit documents and review approvals.

## How HITL Works

This system implements **Human-In-The-Loop (HITL)** approval using Temporal signals:

### 5-Step Signal Flow

1. **Submit**: User submits a document via the FastAPI UI (`POST /submissions`)
   - Creates a `SubmissionInput` with title, submitter, and content
   - Calls `client.start_workflow("DocumentApprovalWorkflow", submission, task_queue="doc-approval")`
   - Returns `workflow_id` to the user

2. **Wait**: The workflow enters a wait state
   - `DocumentApprovalWorkflow.run()` calls `workflow.wait_condition(lambda: self.review is not None, timeout=timedelta(minutes=30))`
   - The workflow is now blocked, waiting for a human reviewer's decision

3. **Review**: User reviews the document in the UI
   - UI displays pending workflows at `GET /pending`
   - User clicks "Review" and selects a decision (APPROVED, REJECTED, or ESCALATED)

4. **Signal**: The UI sends the decision via signal (`POST /review/{wf_id}`)
   - Calls `client.get_workflow_handle(wf_id).signal("submit_review", ReviewerInput(decision, reviewer))`
   - The signal is delivered to the workflow's `@workflow.signal` handler: `submit_review()`
   - This sets `self.review = reviewer_input`, unblocking the `wait_condition`

5. **Record**: The workflow executes the activity to persist the decision
   - Calls `record_approval_decision(submission, review, submission_id)`
   - Writes the decision to `data/decisions.jsonl` with timestamp
   - Returns `ApprovalDecision` to complete the workflow

### 30-Minute Timeout

If no reviewer submits a decision within 30 minutes:
- The `wait_condition` timeout fires, raising `ApplicationError`
- The workflow catches the exception and escalates: `ReviewerInput(decision=DecisionType.ESCALATED, reviewer=None)`
- The decision is recorded as ESCALATED and the workflow completes

This ensures workflows never hang indefinitely — they auto-escalate after 30 minutes of inactivity.
