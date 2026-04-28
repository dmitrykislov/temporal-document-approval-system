from typing import Optional, Dict, List
from html import escape

from fastapi import FastAPI
from fastapi.responses import HTMLResponse
from temporalio.client import Client, WorkflowEnvironment

from src.models import ReviewerInput, SubmissionInput
from src.doc_approval.workflow import DocumentApprovalWorkflow

app = FastAPI()

_client: Optional[Client] = None
_env: Optional[WorkflowEnvironment] = None


def set_test_env(env: WorkflowEnvironment) -> None:
    global _env
    _env = env


async def get_client() -> Client:
    global _client
    if _client is None:
        if _env is not None:
            _client = await Client.connect(_env)
        else:
            _client = await Client.connect("localhost:7233")
    return _client


@app.get("/", response_class=HTMLResponse)
async def get_root() -> str:
    client: Client = await get_client()
    pending_ids: List[str] = []
    async for workflow in client.list_workflows(
        'ExecutionStatus = "RUNNING"'
    ):
        pending_ids.append(workflow.id)

    rows: str = ""
    for wf_id in pending_ids:
        escaped_id = escape(wf_id)
        rows += f'<tr><td>{escaped_id}</td><td><button onclick="approveWorkflow(\'{escaped_id}\')" class="btn-approve">Approve</button> <button onclick="rejectWorkflow(\'{escaped_id}\')" class="btn-reject">Reject</button></td></tr>'

    html = f"""
    <!DOCTYPE html>
    <html>
    <head>
        <title>Document Approval System</title>
        <style>
            body {{ font-family: Arial, sans-serif; margin: 20px; }}
            table {{ border-collapse: collapse; width: 100%; }}
            th, td {{ border: 1px solid #ddd; padding: 8px; text-align: left; }}
            th {{ background-color: #f2f2f2; }}
            .btn-approve {{ background-color: #4CAF50; color: white; padding: 5px 10px; border: none; cursor: pointer; }}
            .btn-reject {{ background-color: #f44336; color: white; padding: 5px 10px; border: none; cursor: pointer; }}
            .form-section {{ margin-top: 20px; padding: 10px; border: 1px solid #ddd; }}
        </style>
    </head>
    <body>
        <h1>Document Approval System</h1>
        <div class="form-section">
            <h2>Submit Document</h2>
            <form id="submitForm">
                <label>Title: <input type="text" id="title" required></label><br>
                <label>Submitter: <input type="email" id="submitter" required></label><br>
                <label>Content: <textarea id="content" required></textarea></label><br>
                <button type="submit">Submit</button>
            </form>
        </div>
        <h2>Pending Submissions</h2>
        <table>
            <tr><th>Workflow ID</th><th>Actions</th></tr>
            {rows}
        </table>
        <script>
            document.getElementById('submitForm').addEventListener('submit', async (e) => {{
                e.preventDefault();
                const submission = {{
                    title: document.getElementById('title').value,
                    submitter: document.getElementById('submitter').value,
                    content: document.getElementById('content').value,
                }};
                const response = await fetch('/submissions', {{
                    method: 'POST',
                    headers: {{'Content-Type': 'application/json'}},
                    body: JSON.stringify(submission),
                }});
                if (response.ok) {{
                    alert('Submission created');
                    location.reload();
                }} else {{
                    alert('Error submitting');
                }}
            }});
            async function approveWorkflow(wfId) {{
                const response = await fetch(`/review/${{wfId}}`, {{
                    method: 'POST',
                    headers: {{'Content-Type': 'application/json'}},
                    body: JSON.stringify({{decision: 'APPROVED', reviewer: 'admin'}}),
                }});
                if (response.ok) {{
                    alert('Approved');
                    location.reload();
                }}
            }}
            async function rejectWorkflow(wfId) {{
                const response = await fetch(`/review/${{wfId}}`, {{
                    method: 'POST',
                    headers: {{'Content-Type': 'application/json'}},
                    body: JSON.stringify({{decision: 'REJECTED', reviewer: 'admin'}}),
                }});
                if (response.ok) {{
                    alert('Rejected');
                    location.reload();
                }}
            }}
        </script>
    </body>
    </html>
    """
    return html


@app.get("/pending")
async def get_pending() -> Dict[str, List[str]]:
    client: Client = await get_client()
    pending_ids: List[str] = []
    async for workflow in client.list_workflows(
        'ExecutionStatus = "RUNNING"'
    ):
        pending_ids.append(workflow.id)
    return {"pending": pending_ids}


@app.post("/submissions")
async def post_submission(submission: SubmissionInput) -> Dict[str, str]:
    client: Client = await get_client()
    handle = await client.start_workflow(
        DocumentApprovalWorkflow.run,
        submission,
        id=None,
        task_queue="doc-approval",
    )
    return {"workflow_id": handle.id}


@app.post("/review/{workflow_id}")
async def post_review(workflow_id: str, review: ReviewerInput) -> Dict[str, str]:
    client = await get_client()
    handle = client.get_workflow_handle(workflow_id)
    await handle.signal(DocumentApprovalWorkflow.submit_review, review)
    return {"status": "review_submitted"}

