import json
import os
from datetime import datetime, timezone

from temporalio import activity

from src.models import ApprovalDecision, ReviewerInput, SubmissionInput

DECISIONS_FILE = "data/decisions.jsonl"


@activity.defn
async def record_approval_decision(
    submission: SubmissionInput,
    review: ReviewerInput,
    submission_id: str,
) -> ApprovalDecision:
    os.makedirs("data", exist_ok=True)

    workflow_started_ts = activity.info().workflow_run_started_at.timestamp()
    recorded_at = datetime.fromtimestamp(
        workflow_started_ts, tz=timezone.utc
    ).isoformat()

    decision_record = {
        "submission_id": submission_id,
        "title": submission.title,
        "submitter": submission.submitter,
        "content": submission.content,
        "decision": review.decision.value,
        "reviewer": review.reviewer,
        "recorded_at": recorded_at,
    }

    with open(DECISIONS_FILE, "a") as f:
        f.write(json.dumps(decision_record) + "\n")

    return ApprovalDecision(
        submission_id=submission_id,
        decision=review.decision,
        reviewer=review.reviewer,
        recorded_at=recorded_at,
    )
