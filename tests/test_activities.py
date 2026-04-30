from pathlib import Path

import pytest
from temporalio.testing import ActivityEnvironment

from src.doc_approval.activities import record_approval_decision, send_reminder
from src.doc_approval.audit import fetch_decision
from src.models import DecisionType, ReviewerInput, SubmissionInput


@pytest.fixture
def patched_db(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> Path:
    db = tmp_path / "audit.db"
    monkeypatch.setattr("src.doc_approval.audit.DECISIONS_DB", db)
    return db


async def test_record_approval_decision_writes_row(patched_db: Path):
    env = ActivityEnvironment()
    submission = SubmissionInput(title="t", submitter="alice@x.com", content="hello")
    review = ReviewerInput(decision=DecisionType.APPROVED, reviewer="bob@x.com")

    out = await env.run(
        record_approval_decision, submission, review, "wf-1", "2026-04-29T00:00:00"
    )

    assert out.submission_id == "wf-1"
    assert out.decision is DecisionType.APPROVED
    row = fetch_decision("wf-1", db_path=patched_db)
    assert row is not None
    assert row["title"] == "t"
    assert row["decision"] == "APPROVED"
    assert row["reviewer"] == "bob@x.com"


async def test_record_approval_decision_idempotent(patched_db: Path):
    env = ActivityEnvironment()
    submission = SubmissionInput(title="t", submitter="alice@x.com", content="c")
    review = ReviewerInput(decision=DecisionType.APPROVED)

    await env.run(record_approval_decision, submission, review, "wf-2", "ts1")
    await env.run(record_approval_decision, submission, review, "wf-2", "ts2")

    row = fetch_decision("wf-2", db_path=patched_db)
    assert row is not None
    # First write wins.
    assert row["recorded_at"] == "ts1"


async def test_send_reminder_logs(caplog: pytest.LogCaptureFixture):
    env = ActivityEnvironment()
    submission = SubmissionInput(title="t", submitter="alice@x.com", content="c")
    with caplog.at_level("INFO"):
        await env.run(send_reminder, submission, "wf-3")
    assert any("REMINDER" in r.message for r in caplog.records)
