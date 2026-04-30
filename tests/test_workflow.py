"""End-to-end workflow tests against a live Temporal server.

These tests connect to the address in `TEMPORAL_TARGET` (default
`localhost:7233`). If no server is reachable, the suite is skipped — start the
docker-compose stack (`docker compose up`) or `temporal server start-dev`.
The reminder/escalation timers are monkeypatched to milliseconds so the suite
runs in under a few seconds.
"""
from __future__ import annotations

import asyncio
import contextlib
import os
import uuid
from datetime import timedelta
from pathlib import Path

import pytest
from temporalio.client import Client
from temporalio.worker import UnsandboxedWorkflowRunner, Worker

import src.doc_approval.workflow as workflow_module
from src.doc_approval.activities import record_approval_decision, send_reminder
from src.doc_approval.converter import pydantic_data_converter
from src.doc_approval.workflow import DocumentApprovalWorkflow
from src.models import DecisionType, ReviewerInput, SubmissionInput

TEMPORAL_TARGET = os.getenv("TEMPORAL_TARGET", "localhost:7233")


@pytest.fixture(scope="module")
async def client() -> Client:
    try:
        c = await asyncio.wait_for(
            Client.connect(TEMPORAL_TARGET, data_converter=pydantic_data_converter),
            timeout=4,
        )
    except (asyncio.TimeoutError, RuntimeError, OSError, Exception) as e:
        pytest.skip(f"Temporal server at {TEMPORAL_TARGET} unavailable: {e}")
    return c


@pytest.fixture
def short_timeouts(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setattr(workflow_module, "REMINDER_AFTER", timedelta(seconds=1))
    monkeypatch.setattr(
        workflow_module, "ESCALATE_AFTER_REMINDER", timedelta(seconds=1)
    )
    monkeypatch.setattr(
        workflow_module, "TOTAL_TIMEOUT_LEGACY", timedelta(seconds=2)
    )


@pytest.fixture
def patched_db(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> Path:
    db = tmp_path / "audit.db"
    monkeypatch.setattr("src.doc_approval.audit.DECISIONS_DB", db)
    return db


def _queue() -> str:
    return f"q-{uuid.uuid4().hex[:8]}"


def _wf_id() -> str:
    return f"wf-{uuid.uuid4().hex[:10]}"


async def _make_worker(client: Client, queue: str) -> Worker:
    # Unsandboxed runner so monkeypatched module-level timeouts in
    # `src.doc_approval.workflow` are honoured by the workflow code.
    return Worker(
        client,
        task_queue=queue,
        workflows=[DocumentApprovalWorkflow],
        activities=[record_approval_decision, send_reminder],
        workflow_runner=UnsandboxedWorkflowRunner(),
    )


async def test_workflow_records_approve(client, short_timeouts, patched_db):
    queue = _queue()
    async with await _make_worker(client, queue):
        handle = await client.start_workflow(
            DocumentApprovalWorkflow.run,
            SubmissionInput(title="t", submitter="alice@x.com", content="c"),
            id=_wf_id(),
            task_queue=queue,
        )
        await handle.signal(
            DocumentApprovalWorkflow.submit_review,
            ReviewerInput(decision=DecisionType.APPROVED, reviewer="bob"),
        )
        result = await handle.result()
        assert result.decision is DecisionType.APPROVED


async def test_workflow_records_reject(client, short_timeouts, patched_db):
    queue = _queue()
    async with await _make_worker(client, queue):
        handle = await client.start_workflow(
            DocumentApprovalWorkflow.run,
            SubmissionInput(title="t", submitter="alice@x.com", content="c"),
            id=_wf_id(),
            task_queue=queue,
        )
        await handle.signal(
            DocumentApprovalWorkflow.submit_review,
            ReviewerInput(decision=DecisionType.REJECTED, reviewer="bob"),
        )
        result = await handle.result()
        assert result.decision is DecisionType.REJECTED


async def test_workflow_escalates_on_total_timeout(client, short_timeouts, patched_db):
    queue = _queue()
    async with await _make_worker(client, queue):
        handle = await client.start_workflow(
            DocumentApprovalWorkflow.run,
            SubmissionInput(title="t", submitter="alice@x.com", content="c"),
            id=_wf_id(),
            task_queue=queue,
        )
        result = await asyncio.wait_for(handle.result(), timeout=20)
        assert result.decision is DecisionType.ESCALATED


async def test_workflow_query_status_pending(client, short_timeouts, patched_db):
    queue = _queue()
    async with await _make_worker(client, queue):
        handle = await client.start_workflow(
            DocumentApprovalWorkflow.run,
            SubmissionInput(title="Q4", submitter="alice@x.com", content="c"),
            id=_wf_id(),
            task_queue=queue,
        )
        # Tiny delay so the workflow advances to wait_condition.
        await asyncio.sleep(0.05)
        from src.models import SubmissionStatus

        status = await handle.query("status", result_type=SubmissionStatus)
        assert status.review_received is False
        assert status.title == "Q4"
        await handle.signal(
            DocumentApprovalWorkflow.submit_review,
            ReviewerInput(decision=DecisionType.APPROVED, reviewer="bob"),
        )
        await handle.result()


async def test_workflow_double_signal_first_decision_wins(client, short_timeouts, patched_db):  # noqa: E501
    queue = _queue()
    async with await _make_worker(client, queue):
        handle = await client.start_workflow(
            DocumentApprovalWorkflow.run,
            SubmissionInput(title="t", submitter="alice@x.com", content="c"),
            id=_wf_id(),
            task_queue=queue,
        )
        await handle.signal(
            DocumentApprovalWorkflow.submit_review,
            ReviewerInput(decision=DecisionType.APPROVED, reviewer="bob"),
        )
        with contextlib.suppress(Exception):
            await handle.signal(
                DocumentApprovalWorkflow.submit_review,
                ReviewerInput(decision=DecisionType.REJECTED, reviewer="carol"),
            )
        result = await handle.result()
        assert result.decision is DecisionType.APPROVED
