from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse, JSONResponse
from html import escape
from temporalio.client import Client

from src.models import SubmissionInput, ReviewerInput, DecisionType
from src.doc_approval.workflow import DocumentApprovalWorkflow

app = FastAPI()


async def get_client() -> Client:
    return await Client.connect("localhost:7233")


@app.get("/", response_class=HTMLResponse)
async def get_root() -> str:
    client = await get_client()
    pending_ids = []
    async for workflow in client.list_workflows(
        "WorkflowType = 'DocumentApprovalWorkflow' AND ExecutionStatus = 'RUNNING'"
    ):
        pending_ids.append(workflow.id)

    pending_html = ""
    for wf_id in pending_ids:
        escaped_id = escape(wf_id)
        pending_html += f'<li>{escaped_id}</li>'

    html_content = f"""
    <!DOCTYPE html>
    <html>
    <head>
        <title>Document Approval System</title>
        <style>
            body {{ font-family: Arial, sans-serif; margin: 20px; }}
            .section {{ margin-bottom: 30px; }}
            button {{ padding: 10px 20px; background-color: #007bff; color: white; border: none; cursor: pointer; }}
            button:hover {{ background-color: #0056b3; }}
            input {{ padding: 8px; margin: 5px 0; width: 300px; }}
            ul {{ list-style-type: none; padding: 0; }}
            li {{ padding: 8px; background-color: #f0f0f0; margin: 5px 0; }}
        </style>
    </head>
    <body>
        <h1>Document Approval System</h1>
        <div class='section'>
            <h2>Pending Submissions</h2>
            <ul>
                {pending_html}
            </ul>
        </div>
        <div class='section'>
            <h2>Submit Document</h2>
            <form id='submitForm'>
                <div>
                    <label>Title:</label><br>
                    <input type='text' id='title' name='title' required>
                </div>
                <div>
                    <label>Submitter:</label><br>
                    <input type='email' id='submitter' name='submitter' required>
                </div>
                <div>
                    <label>Content:</label><br>
                    <textarea id='content' name='content' rows='5' cols='40' required></textarea>
                </div>
                <button type='submit'>Submit Document</button>
            </form>
        </div>
        <script>
            document.getElementById('submitForm').addEventListener('submit', async (e) => {{
                e.preventDefault();
                const data = {{
                    title: document.getElementById('title').value,
                    submitter: document.getElementById('submitter').value,
                    content: document.getElementById('content').value,
                }};
                const response = await fetch('/submissions', {{
                    method: 'POST',
                    headers: {{'Content-Type': 'application/json'}},
                    body: JSON.stringify(data),
                }});
                const result = await response.json();
                alert('Workflow started: ' + result.workflow_id);
                location.reload();
            }});
        </script>
    </body>
    </html>
    """
    return html_content


@app.get("/pending")
async def get_pending() -> JSONResponse:
    client = await get_client()
    pending_ids = []
    async for workflow in client.list_workflows(
        "WorkflowType = 'DocumentApprovalWorkflow' AND ExecutionStatus = 'RUNNING'"
    ):
        pending_ids.append(workflow.id)
    return JSONResponse({"pending": pending_ids})


@app.post("/submissions")
async def post_submission(submission: SubmissionInput) -> JSONResponse:
    client = await get_client()
    handle = await client.start_workflow(
        DocumentApprovalWorkflow.run,
        submission,
        id=None,
        task_queue="doc-approval",
    )
    return JSONResponse({"workflow_id": handle.id})


@app.post("/review/{wf}")
async def post_review(wf: str, review: ReviewerInput) -> JSONResponse:
    client = await get_client()
    handle = client.get_workflow_handle(wf)
    await handle.signal(DocumentApprovalWorkflow.submit_review, review)
    return JSONResponse({"status": "review_submitted"})
