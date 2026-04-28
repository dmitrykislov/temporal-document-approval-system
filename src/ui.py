import html
import json
import uuid
from typing import Optional

from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse
from temporalio.client import Client

from src.models import DecisionType, ReviewerInput, SubmissionInput
from src.doc_approval.workflow import DocumentApprovalWorkflow

app = FastAPI()

TEMPORAL_HOST = "localhost"
TEMPORAL_PORT = 7233
TASK_QUEUE = "doc-approval"

client: Optional[Client] = None


async def get_client() -> Client:
    global client
    if client is None:
        client = await Client.connect(f"{TEMPORAL_HOST}:{TEMPORAL_PORT}")
    return client


@app.get("/", response_class=HTMLResponse)
async def get_root() -> str:
    c = await get_client()
    pending_ids = await get_pending_submissions()
    pending_html = ""
    for wf_id in pending_ids:
        escaped_wf_id = html.escape(wf_id)
        pending_html += f"<li>{escaped_wf_id} <button onclick=\"reviewWorkflow('{escaped_wf_id}', 'APPROVED')\" style=\"margin-left: 10px;\">Approve</button> <button onclick=\"reviewWorkflow('{escaped_wf_id}', 'REJECTED')\" style=\"margin-left: 5px;\">Reject</button></li>"
    return f"""
    <!DOCTYPE html>
    <html>
    <head>
        <title>Document Approval</title>
        <style>
            body {{ font-family: Arial, sans-serif; margin: 20px; }}
            h1 {{ color: #333; }}
            form {{ margin-bottom: 20px; }}
            input, textarea {{ display: block; margin: 10px 0; padding: 8px; width: 300px; }}
            button {{ padding: 8px 16px; background-color: #007bff; color: white; border: none; cursor: pointer; }}
            button:hover {{ background-color: #0056b3; }}
            ul {{ list-style-type: none; padding: 0; }}
            li {{ padding: 10px; background-color: #f0f0f0; margin: 5px 0; border-radius: 4px; }}
        </style>
    </head>
    <body>
        <h1>Document Approval System</h1>
        <h2>Submit Document</h2>
        <form id="submitForm">
            <input type="text" id="title" placeholder="Title" required>
            <input type="text" id="submitter" placeholder="Submitter Email" required>
            <textarea id="content" placeholder="Content" required></textarea>
            <button type="submit">Submit</button>
        </form>
        <h2>Pending Submissions</h2>
        <ul>
            {pending_html}
        </ul>
        <script>
            document.getElementById('submitForm').addEventListener('submit', async (e) => {{
                e.preventDefault();
                const title = document.getElementById('title').value;
                const submitter = document.getElementById('submitter').value;
                const content = document.getElementById('content').value;
                const response = await fetch('/submissions', {{
                    method: 'POST',
                    headers: {{ 'Content-Type': 'application/json' }},
                    body: JSON.stringify({{ title, submitter, content }})
                }});
                const data = await response.json();
                alert('Workflow started: ' + data.workflow_id);
                location.reload();
            }});
            async function reviewWorkflow(wfId, decision) {{
                const reviewer = prompt('Enter reviewer email:');
                if (!reviewer) return;
                const response = await fetch(`/review/${{wfId}}`, {{
                    method: 'POST',
                    headers: {{ 'Content-Type': 'application/json' }},
                    body: JSON.stringify({{ decision, reviewer }})
                }});
                if (response.ok) {{
                    alert('Review submitted');
                    location.reload();
                }} else {{
                    alert('Error submitting review');
                }}
            }}
        </script>
    </body>
    </html>
    """


async def get_pending_submissions() -> list[str]:
    c = await get_client()
    pending = []
    async for workflow in c.list_workflows("ExecutionStatus = 'Running'"):
        pending.append(workflow.id)
    return pending


@app.get("/pending")
async def get_pending() -> dict[str, list[str]]:
    pending_ids = await get_pending_submissions()
    return {"pending": pending_ids}


@app.post("/submissions")
async def post_submission(submission: SubmissionInput) -> dict[str, str]:
    c = await get_client()
    workflow_id = str(uuid.uuid4())
    handle = await c.start_workflow(
        DocumentApprovalWorkflow.run,
        submission,
        id=workflow_id,
        task_queue=TASK_QUEUE,
    )
    return {"workflow_id": workflow_id}


@app.post("/review/{workflow_id}")
async def post_review(workflow_id: str, review: ReviewerInput) -> dict[str, str]:
    c = await get_client()
    try:
        handle = c.get_workflow_handle(workflow_id)
        await handle.signal(DocumentApprovalWorkflow.submit_review, review)
        return {"status": "review_submitted"}
    except Exception as e:
        raise HTTPException(status_code=404, detail=str(e))
