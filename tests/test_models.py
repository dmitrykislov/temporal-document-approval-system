import json
from datetime import datetime

import pytest

from src.models import ApprovalDecision, DecisionType, ReviewerInput, SubmissionInput


def test_submission_input_instantiation():
    sub = SubmissionInput(
        title="Test Doc",
        submitter="alice@example.com",
        content="Lorem ipsum",
    )
    assert sub.title == "Test Doc"
    assert sub.submitter == "alice@example.com"
    assert sub.content == "Lorem ipsum"


def test_reviewer_input_with_approved_decision():
    review = ReviewerInput(
        decision=DecisionType.APPROVED,
        reviewer_name="bob@example.com",
    )
    assert review.decision == DecisionType.APPROVED
    assert review.reviewer_name == "bob@example.com"


def test_reviewer_input_with_rejected_decision():
    review = ReviewerInput(
        decision=DecisionType.REJECTED,
        reviewer_name="charlie@example.com",
    )
    assert review.decision == DecisionType.REJECTED
    assert review.reviewer_name == "charlie@example.com"


def test_approval_decision_with_reviewer():
    now_iso = datetime.now().isoformat()
    decision = ApprovalDecision(
        submission_id="sub-001",
        decision=DecisionType.APPROVED,
        reviewer="bob@example.com",
        recorded_at=now_iso,
    )
    assert decision.submission_id == "sub-001"
    assert decision.decision == DecisionType.APPROVED
    assert decision.reviewer == "bob@example.com"
    assert decision.recorded_at == now_iso


def test_approval_decision_escalated_no_reviewer():
    now_iso = datetime.now().isoformat()
    decision = ApprovalDecision(
        submission_id="sub-002",
        decision=DecisionType.ESCALATED,
        reviewer=None,
        recorded_at=now_iso,
    )
    assert decision.submission_id == "sub-002"
    assert decision.decision == DecisionType.ESCALATED
    assert decision.reviewer is None
    assert decision.recorded_at == now_iso


def test_approval_decision_json_serializable():
    now_iso = "2026-04-28T10:30:00"
    decision = ApprovalDecision(
        submission_id="sub-003",
        decision=DecisionType.APPROVED,
        reviewer="alice@example.com",
        recorded_at=now_iso,
    )
    serialized = json.dumps(
        {
            "submission_id": decision.submission_id,
            "decision": decision.decision.value,
            "reviewer": decision.reviewer,
            "recorded_at": decision.recorded_at,
        }
    )
    data = json.loads(serialized)
    assert data["submission_id"] == "sub-003"
    assert data["decision"] == "APPROVED"
    assert data["reviewer"] == "alice@example.com"
    assert data["recorded_at"] == now_iso
