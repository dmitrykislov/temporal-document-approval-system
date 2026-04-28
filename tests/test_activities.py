import pytest
from datetime import datetime, timezone
from doc_approval.models import DecisionType, SubmissionInput, ReviewerInput, ApprovalDecision
from doc_approval.activities import record_approval_decision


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
    assert result.recorded_at is not None
