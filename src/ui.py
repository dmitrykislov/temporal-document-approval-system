from __future__ import annotations

import hashlib
import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from typing import Annotated, cast

from fastapi import Depends, FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from temporalio.client import Client
from temporalio.common import WorkflowIDReusePolicy
from temporalio.exceptions import WorkflowAlreadyStartedError
from temporalio.service import RPCError, RPCStatusCode

from src.doc_approval.audit import list_decisions
from src.doc_approval.config import (
    CORS_ORIGINS,
    SEARCH_ATTR_SUBMITTER,
    SEARCH_ATTR_TITLE,
    TASK_QUEUE,
    TEMPORAL_NAMESPACE,
    TEMPORAL_TARGET,
    WORKFLOW_TYPE,
)
from src.doc_approval.converter import pydantic_data_converter
from src.models import (
    DecisionRecord,
    DecisionType,
    PendingSubmission,
    ReviewerInput,
    SubmissionInput,
    SubmissionStatus,
)

log = logging.getLogger(__name__)


def _workflow_id(submission: SubmissionInput) -> str:
    digest = hashlib.sha256(
        f"{submission.submitter}|{submission.title}".encode()
    ).hexdigest()[:16]
    safe_submitter = submission.submitter.replace("@", "-at-").replace("/", "_")
    return f"approval-{safe_submitter}-{digest}"


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    try:
        client = await Client.connect(
            TEMPORAL_TARGET,
            namespace=TEMPORAL_NAMESPACE,
            data_converter=pydantic_data_converter,
        )
        app.state.temporal_client = client
        log.info("Connected to Temporal at %s", TEMPORAL_TARGET)
    except Exception as exc:
        app.state.temporal_client = None
        log.error("Could not connect to Temporal: %s", exc)
    yield


app = FastAPI(title="Document Approval API", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_methods=["*"],
    allow_headers=["*"],
)


def get_temporal_client() -> Client:
    client = getattr(app.state, "temporal_client", None)
    if client is None:
        raise HTTPException(status_code=503, detail="Temporal client not ready")
    return cast(Client, client)


TemporalClient = Annotated[Client, Depends(get_temporal_client)]


@app.get("/healthz")
async def healthz() -> dict:
    ready = getattr(app.state, "temporal_client", None) is not None
    return {"status": "ok" if ready else "starting", "temporal_ready": ready}


@app.get("/pending", response_model=list[PendingSubmission])
async def list_pending(
    client: TemporalClient, include_untitled: bool = False
) -> list[PendingSubmission]:
    """Return running workflows. By default only ones with a title search
    attribute are returned (filters out legacy/test workflows started without
    metadata). Pass ?include_untitled=true to see everything."""
    query = (
        f"WorkflowType = '{WORKFLOW_TYPE}' AND ExecutionStatus = 'Running'"
    )
    items: list[PendingSubmission] = []
    async for wf in client.list_workflows(query):
        sa = wf.search_attributes or {}
        title_vals = sa.get(SEARCH_ATTR_TITLE) or []
        submitter_vals = sa.get(SEARCH_ATTR_SUBMITTER) or []
        title = str(title_vals[0]) if title_vals else None
        submitter = str(submitter_vals[0]) if submitter_vals else None
        if not include_untitled and title is None and submitter is None:
            continue
        items.append(
            PendingSubmission(
                workflow_id=wf.id,
                title=title,
                submitter=submitter,
                started_at=wf.start_time.isoformat() if wf.start_time else None,
            )
        )
    return items


@app.post("/terminate/{wf_id}")
async def terminate(wf_id: str, client: TemporalClient) -> dict:
    """Terminate a running workflow (admin/cleanup)."""
    handle = client.get_workflow_handle(wf_id)
    try:
        await handle.terminate(reason="terminated via UI")
    except RPCError as e:
        if e.status == RPCStatusCode.NOT_FOUND:
            raise HTTPException(
                status_code=404, detail=f"Workflow {wf_id} not found"
            ) from e
        raise
    return {"status": "terminated", "workflow_id": wf_id}


@app.post("/submissions")
async def post_submission(
    submission: SubmissionInput, client: TemporalClient
) -> dict:
    wf_id = _workflow_id(submission)
    try:
        handle = await client.start_workflow(
            WORKFLOW_TYPE,
            submission,
            id=wf_id,
            task_queue=TASK_QUEUE,
            id_reuse_policy=WorkflowIDReusePolicy.REJECT_DUPLICATE,
            search_attributes={
                SEARCH_ATTR_SUBMITTER: [submission.submitter],
                SEARCH_ATTR_TITLE: [submission.title],
            },
        )
    except WorkflowAlreadyStartedError as e:
        raise HTTPException(
            status_code=409,
            detail=(
                "A submission already exists for this submitter+title "
                f"(id={wf_id})"
            ),
        ) from e
    except RPCError as e:
        if e.status == RPCStatusCode.ALREADY_EXISTS:
            raise HTTPException(
                status_code=409,
                detail=(
                    "A submission already exists for this submitter+title "
                    f"(id={wf_id})"
                ),
            ) from e
        raise
    return {"workflow_id": handle.id}


@app.post("/review/{wf_id}")
async def post_review(
    wf_id: str,
    review: ReviewerInput,
    client: TemporalClient,
) -> dict:
    handle = client.get_workflow_handle(wf_id)
    try:
        await handle.signal("submit_review", review)
    except RPCError as e:
        if e.status == RPCStatusCode.NOT_FOUND:
            raise HTTPException(
                status_code=404, detail=f"Workflow {wf_id} not found"
            ) from e
        raise
    return {"status": "review_submitted", "workflow_id": wf_id}


@app.get("/decisions", response_model=list[DecisionRecord])
async def get_decisions(limit: int = 100) -> list[DecisionRecord]:
    """Return recent decisions from the SQLite audit log, newest first."""
    rows = list_decisions(limit=limit)
    return [
        DecisionRecord(
            submission_id=str(r["submission_id"]),
            title=str(r["title"]),
            submitter=str(r["submitter"]),
            decision=DecisionType(str(r["decision"])),
            reviewer=str(r["reviewer"]) if r.get("reviewer") else None,
            recorded_at=str(r["recorded_at"]),
        )
        for r in rows
    ]


@app.get("/status/{wf_id}", response_model=SubmissionStatus)
async def get_status(wf_id: str, client: TemporalClient) -> SubmissionStatus:
    handle = client.get_workflow_handle(wf_id)
    try:
        result: SubmissionStatus = await handle.query(
            "status", result_type=SubmissionStatus
        )
        return result
    except RPCError as e:
        if e.status == RPCStatusCode.NOT_FOUND:
            raise HTTPException(
                status_code=404, detail=f"Workflow {wf_id} not found"
            ) from e
        raise
