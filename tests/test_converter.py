from src.doc_approval.converter import PydanticJSONPayloadConverter
from src.models import ApprovalDecision, DecisionType, ReviewerInput, SubmissionInput


def test_pydantic_converter_round_trips_submission_input():
    conv = PydanticJSONPayloadConverter()
    s = SubmissionInput(title="t", submitter="alice@x.com", content="c")
    p = conv.to_payload(s)
    assert p is not None
    out = conv.from_payload(p, SubmissionInput)
    assert out == s


def test_pydantic_converter_preserves_str_enum():
    conv = PydanticJSONPayloadConverter()
    r = ReviewerInput(decision=DecisionType.REJECTED, reviewer="bob")
    p = conv.to_payload(r)
    assert p is not None
    out = conv.from_payload(p, ReviewerInput)
    assert isinstance(out.decision, DecisionType)
    assert out.decision is DecisionType.REJECTED


def test_pydantic_converter_round_trips_approval_decision():
    conv = PydanticJSONPayloadConverter()
    d = ApprovalDecision(
        submission_id="wf-1",
        decision=DecisionType.APPROVED,
        reviewer=None,
        recorded_at="2026-04-29T00:00:00",
    )
    p = conv.to_payload(d)
    assert p is not None
    out = conv.from_payload(p, ApprovalDecision)
    assert out == d


def test_pydantic_converter_falls_through_for_plain_dict():
    conv = PydanticJSONPayloadConverter()
    p = conv.to_payload({"a": 1})
    assert p is not None
    out = conv.from_payload(p, dict)
    assert out == {"a": 1}
