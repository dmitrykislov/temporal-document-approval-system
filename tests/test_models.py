import pytest
from pydantic import ValidationError

from src.models import (
    ApprovalDecision,
    DecisionType,
    PendingSubmission,
    ReviewerInput,
    SubmissionInput,
    SubmissionStatus,
)


def test_decision_type_values():
    assert DecisionType.APPROVED.value == "APPROVED"
    assert DecisionType("REJECTED") is DecisionType.REJECTED
    assert DecisionType("ESCALATED") is DecisionType.ESCALATED


def test_submission_input_round_trip():
    s = SubmissionInput(title="Q4 review", submitter="alice@x.com", content="hi")
    payload = s.model_dump_json()
    reborn = SubmissionInput.model_validate_json(payload)
    assert reborn == s


def test_submission_input_rejects_blank_title():
    with pytest.raises(ValidationError):
        SubmissionInput(title="", submitter="alice@x.com", content="hi")


def test_submission_input_rejects_short_submitter():
    with pytest.raises(ValidationError):
        SubmissionInput(title="t", submitter="ab", content="c")


def test_reviewer_input_optional_reviewer():
    r = ReviewerInput(decision=DecisionType.APPROVED)
    assert r.reviewer is None
    assert r.decision is DecisionType.APPROVED


def test_reviewer_input_rejects_invalid_decision():
    with pytest.raises(ValidationError):
        ReviewerInput.model_validate({"decision": "MAYBE"})


def test_approval_decision_round_trip():
    d = ApprovalDecision(
        submission_id="abc",
        decision=DecisionType.REJECTED,
        reviewer="bob@x.com",
        recorded_at="2026-04-29T00:00:00",
    )
    reborn = ApprovalDecision.model_validate_json(d.model_dump_json())
    assert reborn == d
    assert reborn.decision is DecisionType.REJECTED


def test_submission_status_defaults():
    st = SubmissionStatus(
        submission_id="x",
        title="t",
        submitter="s",
        review_received=False,
    )
    assert st.decision is None
    assert st.reviewer is None


def test_pending_submission_optional_fields():
    p = PendingSubmission(workflow_id="abc")
    assert p.title is None
    assert p.submitter is None
