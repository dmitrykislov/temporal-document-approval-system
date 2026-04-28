import pytest
from datetime import datetime, timezone
from src.models import DecisionType, SubmissionInput, ReviewerInput, ApprovalDecision
from src.doc_approval.activities import record_approval_decision


@pytest.mark.asyncio
async def test_record_approval_decision_approved(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    submission = SubmissionInput(
        title='Test Doc',
        submitter='user@example.com',
        content='Test content'
    )
    review = ReviewerInput(
        decision=DecisionType.APPROVED,
        reviewer='admin'
    )
    result = await record_approval_decision(submission, review, 'wf-123')
    assert result.submission_id == 'wf-123'
    assert result.decision == DecisionType.APPROVED
    assert result.reviewer == 'admin'
    assert result.ts is not None


@pytest.mark.asyncio
async def test_record_approval_decision_escalated(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    submission = SubmissionInput(
        title='Test Doc',
        submitter='user@example.com',
        content='Test content'
    )
    review = ReviewerInput(
        decision=DecisionType.ESCALATED,
        reviewer=None
    )
    result = await record_approval_decision(submission, review, 'wf-456')
    assert result.submission_id == 'wf-456'
    assert result.decision == DecisionType.ESCALATED
    assert result.reviewer is None
    assert result.ts is not None
