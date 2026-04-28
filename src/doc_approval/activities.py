import fcntl
import json
import os
from datetime import datetime

from temporalio import activity

from src.models import ApprovalDecision, DecisionType, ReviewerInput, SubmissionInput


DECISIONS_FILE = "data/decisions.jsonl"


@activity.defn
async def record_approval_decision(
    submission: SubmissionInput,
    review: ReviewerInput,
    submission_id: str,
) -> ApprovalDecision:
    os.makedirs("data", exist_ok=True)

    recorded_at: str = datetime.fromtimestamp(
        activity.info().workflow_run_started_at.timestamp()
    ).isoformat()

    decision_record = {
        "submission_id": submission_id,
        "title": submission.title,
        "submitter": submission.submitter,
        "content": submission.content,
        "decision": review.decision.value if isinstance(review.decision, DecisionType) else review.decision,
        "reviewer": review.reviewer,
        "recorded_at": recorded_at,
    }

    with open(DECISIONS_FILE, "a") as f:
        fcntl.flock(f.fileno(), fcntl.LOCK_EX)
        try:
            f.write(json.dumps(decision_record) + "\n")
        finally:
            fcntl.flock(f.fileno(), fcntl.LOCK_UN)

    return ApprovalDecision(
        submission_id=submission_id,
        decision=review.decision,
        reviewer=review.reviewer,
        recorded_at=recorded_at,
    )
