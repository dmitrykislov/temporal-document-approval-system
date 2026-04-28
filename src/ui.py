from html import escape
from typing import Optional

from fastapi import FastAPI
from fastapi.responses import HTMLResponse
from temporalio.client import Client

from src.models import DecisionType, ReviewerInput, SubmissionInput

app = FastAPI()


async def get_client() -> Client:
    return await Client.connect("localhost:7233")


@app.get("/", response_class=HTMLResponse)
async def root() -> str:
    client = await get_client()
    workflows = []
    async for wf in client.list_workflows("WorkflowType = 'DocumentApprovalWorkflow'"):
        workflows.append(wf.id)

    workflow_rows = ""
    for wf_id in workflows:
        escaped_id = escape(wf_id)
        workflow_rows += f'<tr><td>{escaped_id}</td><td><button onclick="reviewWorkflow(\'{escaped_id}\')">Review</button></td></tr>'

    return f"""
    <!DOCTYPE html>
    <html>
    <head>
        <title>Document Approval System</title>
        <style>
            body {{ font-family: Arial, sans-serif; margin: 20px; }}
            table {{ border-collapse: collapse; width: 100%; }}
            th, td {{ border: 1px solid #ddd; padding: 8px; text-align: left; }}
            th {{ background-color: #f2f2f2; }}
            button {{ padding: 5px 10px; cursor: pointer; }}
        </style>
    </head>
    <body>
        <h1>Document Approval System</h1>
        <h2>Submit Document</h2>
        <form id="submitForm">
            <label>Title: <input type="text" name="title" required></label><br>
            <label>Submitter: <input type="email" name="submitter" required></label><br>
            <label>Content: <textarea name="content" required></textarea></label><br>
            <button type="submit">Submit</button>
        </form>
        <h2>Pending Approvals</h2>
        <table>
            <tr><th>Workflow ID</th><th>Action</th></tr>
            {workflow_rows}
        </table>
        <script>
            document.getElementById('submitForm').addEventListener('submit', async (e) => {{
                e.preventDefault();
                const formData = new FormData(e.target);
                const response = await fetch('/submissions', {{
                    method: 'POST',
                    headers: {{'Content-Type': 'application/json'}},
                    body: JSON.stringify(Object.fromEntries(formData))
                }});
                const data = await response.json();
                alert('Workflow started: ' + data.workflow_id);
                location.reload();
            }});
            function reviewWorkflow(wfId) {{
                const decision = prompt('Decision (APPROVED/REJECTED/ESCALATED):', 'APPROVED');
                if (decision) {{
                    fetch(`/review/${{wfId}}`, {{
                        method: 'POST',
                        headers: {{'Content-Type': 'application/json'}},
                        body: JSON.stringify({{ decision, reviewer: 'reviewer@example.com' }})
                    }}).then(() => location.reload());
                }}
            }}
        </script>
    </body>
    </html>
    """


@app.get("/pending")
async def get_pending() -> dict:
    client = await get_client()
    pending = []
    async for wf in client.list_workflows("WorkflowType = 'DocumentApprovalWorkflow'"):
        pending.append(wf.id)
    return {"pending": pending}


@app.post("/submissions")
async def post_submission(submission: SubmissionInput) -> dict:
    client = await get_client()
    handle = await client.start_workflow(
        "DocumentApprovalWorkflow",
        submission,
        task_queue="doc-approval",
    )
    return {"workflow_id": handle.id}


@app.post("/review/{wf_id}")
async def post_review(wf_id: str, review: ReviewerInput) -> dict:
    client = await get_client()
    handle = client.get_workflow_handle(wf_id)
    await handle.signal("submit_review", review)
    return {"status": "review_submitted"}
