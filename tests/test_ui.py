from collections.abc import AsyncIterator
from datetime import datetime, timezone
from typing import Any, Optional
from unittest.mock import AsyncMock, MagicMock

import pytest
from fastapi.testclient import TestClient
from temporalio.service import RPCError, RPCStatusCode

import src.ui as ui_module
from src.models import DecisionType


def _fake_workflow_execution(
    wf_id: str,
    title: str,
    submitter: str,
    started_at: Optional[datetime] = None,
) -> Any:
    sa = {
        "SubmissionTitle": [title],
        "SubmissionSubmitter": [submitter],
    }
    return MagicMock(
        id=wf_id,
        search_attributes=sa,
        start_time=started_at or datetime(2026, 4, 29, tzinfo=timezone.utc),
    )


@pytest.fixture
def client_with_mocks():
    fake = MagicMock()
    fake.start_workflow = AsyncMock()
    fake.get_workflow_handle = MagicMock()

    async def empty_iter() -> AsyncIterator[Any]:
        if False:
            yield
    fake.list_workflows = MagicMock(return_value=empty_iter())

    ui_module.app.state.temporal_client = fake
    yield fake
    ui_module.app.state.temporal_client = None


def test_healthz_when_ready(client_with_mocks):
    with TestClient(ui_module.app) as c:
        # Do not allow lifespan to overwrite our mock — re-set after entering.
        ui_module.app.state.temporal_client = client_with_mocks
        r = c.get("/healthz")
    assert r.status_code == 200
    body = r.json()
    assert body["temporal_ready"] is True


def test_pending_returns_running_only(client_with_mocks):
    async def gen() -> AsyncIterator[Any]:
        yield _fake_workflow_execution("wf-1", "Q4 review", "alice@x.com")
        yield _fake_workflow_execution("wf-2", "another", "carol@x.com")

    client_with_mocks.list_workflows.return_value = gen()
    c = TestClient(ui_module.app)
    ui_module.app.state.temporal_client = client_with_mocks
    r = c.get("/pending")
    assert r.status_code == 200
    items = r.json()
    assert {i["workflow_id"] for i in items} == {"wf-1", "wf-2"}
    assert items[0]["title"] == "Q4 review"
    assert items[0]["submitter"] == "alice@x.com"

    called_query = client_with_mocks.list_workflows.call_args[0][0]
    assert "ExecutionStatus = 'Running'" in called_query
    assert "WorkflowType = 'DocumentApprovalWorkflow'" in called_query


def test_pending_filters_workflows_without_title(client_with_mocks):
    """Legacy/test workflows started without search attributes shouldn't
    appear in the default /pending response — they pollute the UI."""

    async def gen() -> AsyncIterator[Any]:
        yield _fake_workflow_execution("wf-real", "Q4", "alice@x.com")
        # Workflow without search attributes — should be filtered out
        bare = MagicMock(
            id="wf-bare",
            search_attributes={},
            start_time=datetime(2026, 4, 29, tzinfo=timezone.utc),
        )
        yield bare

    client_with_mocks.list_workflows.return_value = gen()
    c = TestClient(ui_module.app)
    ui_module.app.state.temporal_client = client_with_mocks
    r = c.get("/pending")
    assert r.status_code == 200
    assert {i["workflow_id"] for i in r.json()} == {"wf-real"}


def test_pending_with_include_untitled_returns_all(client_with_mocks):
    async def gen() -> AsyncIterator[Any]:
        bare = MagicMock(
            id="wf-bare",
            search_attributes={},
            start_time=datetime(2026, 4, 29, tzinfo=timezone.utc),
        )
        yield bare

    client_with_mocks.list_workflows.return_value = gen()
    c = TestClient(ui_module.app)
    ui_module.app.state.temporal_client = client_with_mocks
    r = c.get("/pending?include_untitled=true")
    assert r.status_code == 200
    assert {i["workflow_id"] for i in r.json()} == {"wf-bare"}


def test_terminate_workflow(client_with_mocks):
    handle = MagicMock()
    handle.terminate = AsyncMock()
    client_with_mocks.get_workflow_handle.return_value = handle

    c = TestClient(ui_module.app)
    ui_module.app.state.temporal_client = client_with_mocks
    r = c.post("/terminate/wf-1")
    assert r.status_code == 200
    handle.terminate.assert_awaited_once()


def test_terminate_404_when_missing(client_with_mocks):
    handle = MagicMock()
    handle.terminate = AsyncMock(
        side_effect=RPCError("missing", RPCStatusCode.NOT_FOUND, b"")
    )
    client_with_mocks.get_workflow_handle.return_value = handle

    c = TestClient(ui_module.app)
    ui_module.app.state.temporal_client = client_with_mocks
    r = c.post("/terminate/wf-x")
    assert r.status_code == 404


def test_post_submission_starts_with_deterministic_id_and_search_attrs(client_with_mocks):  # noqa: E501
    handle = MagicMock()
    handle.id = "approval-alice-at-x.com-deadbeef"
    client_with_mocks.start_workflow.return_value = handle

    c = TestClient(ui_module.app)
    ui_module.app.state.temporal_client = client_with_mocks
    r = c.post(
        "/submissions",
        json={"title": "Q4 review", "submitter": "alice@x.com", "content": "hi"},
    )
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["workflow_id"].startswith("approval-alice-at-x.com-")

    kwargs = client_with_mocks.start_workflow.call_args.kwargs
    assert kwargs["task_queue"] == "doc-approval"
    assert kwargs["search_attributes"]["SubmissionSubmitter"] == ["alice@x.com"]
    assert kwargs["search_attributes"]["SubmissionTitle"] == ["Q4 review"]
    assert kwargs["id"].startswith("approval-alice-at-x.com-")


def test_post_submission_409_on_duplicate(client_with_mocks):
    from temporalio.exceptions import WorkflowAlreadyStartedError

    client_with_mocks.start_workflow.side_effect = WorkflowAlreadyStartedError(
        "approval-x", "DocumentApprovalWorkflow"
    )
    c = TestClient(ui_module.app)
    ui_module.app.state.temporal_client = client_with_mocks
    r = c.post(
        "/submissions",
        json={"title": "Q4 review", "submitter": "alice@x.com", "content": "hi"},
    )
    assert r.status_code == 409


def test_post_submission_409_on_rpc_already_exists(client_with_mocks):
    client_with_mocks.start_workflow.side_effect = RPCError(
        "duplicate", RPCStatusCode.ALREADY_EXISTS, b""
    )
    c = TestClient(ui_module.app)
    ui_module.app.state.temporal_client = client_with_mocks
    r = c.post(
        "/submissions",
        json={"title": "Q4 review", "submitter": "alice@x.com", "content": "hi"},
    )
    assert r.status_code == 409


def test_post_submission_422_on_invalid_input(client_with_mocks):
    c = TestClient(ui_module.app)
    ui_module.app.state.temporal_client = client_with_mocks
    r = c.post(
        "/submissions",
        json={"title": "", "submitter": "", "content": ""},
    )
    assert r.status_code == 422


def test_post_review_signals_workflow(client_with_mocks):
    handle = MagicMock()
    handle.signal = AsyncMock()
    client_with_mocks.get_workflow_handle.return_value = handle

    c = TestClient(ui_module.app)
    ui_module.app.state.temporal_client = client_with_mocks
    r = c.post(
        "/review/wf-1",
        json={"decision": "APPROVED", "reviewer": "bob@x.com"},
    )
    assert r.status_code == 200
    handle.signal.assert_awaited_once()
    args = handle.signal.call_args.args
    assert args[0] == "submit_review"
    assert args[1].decision is DecisionType.APPROVED


def test_post_review_404_when_workflow_missing(client_with_mocks):
    handle = MagicMock()
    handle.signal = AsyncMock(
        side_effect=RPCError("missing", RPCStatusCode.NOT_FOUND, b"")
    )
    client_with_mocks.get_workflow_handle.return_value = handle

    c = TestClient(ui_module.app)
    ui_module.app.state.temporal_client = client_with_mocks
    r = c.post(
        "/review/wf-x",
        json={"decision": "APPROVED", "reviewer": "bob@x.com"},
    )
    assert r.status_code == 404


def test_post_review_422_on_invalid_decision(client_with_mocks):
    c = TestClient(ui_module.app)
    ui_module.app.state.temporal_client = client_with_mocks
    r = c.post(
        "/review/wf-1",
        json={"decision": "MAYBE", "reviewer": "bob@x.com"},
    )
    assert r.status_code == 422


def test_503_when_temporal_client_not_ready():
    ui_module.app.state.temporal_client = None
    c = TestClient(ui_module.app)
    ui_module.app.state.temporal_client = None
    r = c.get("/pending")
    assert r.status_code == 503


def test_get_decisions_returns_audit_rows(client_with_mocks, monkeypatch, tmp_path):
    from src.doc_approval.audit import insert_decision

    db = tmp_path / "audit.db"
    monkeypatch.setattr("src.doc_approval.audit.DECISIONS_DB", db)
    insert_decision(
        submission_id="wf-1",
        title="Q4",
        submitter="alice@x.com",
        content="hello",
        decision="APPROVED",
        reviewer="bob@x.com",
        recorded_at="2026-04-29T10:00:00",
        db_path=db,
    )
    c = TestClient(ui_module.app)
    ui_module.app.state.temporal_client = client_with_mocks
    r = c.get("/decisions")
    assert r.status_code == 200
    body = r.json()
    assert len(body) == 1
    assert body[0]["submission_id"] == "wf-1"
    assert body[0]["decision"] == "APPROVED"
    assert body[0]["reviewer"] == "bob@x.com"
