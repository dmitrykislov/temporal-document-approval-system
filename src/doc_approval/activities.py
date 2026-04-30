from __future__ import annotations

from temporalio import activity

from src.doc_approval.audit import insert_decision
from src.models import ApprovalDecision, ReviewerInput, SubmissionInput


@activity.defn
async def record_approval_decision(
    submission: SubmissionInput,
    review: ReviewerInput,
    submission_id: str,
    recorded_at: str,
) -> ApprovalDecision:
    inserted = insert_decision(
        submission_id=submission_id,
        title=submission.title,
        submitter=submission.submitter,
        content=submission.content,
        decision=review.decision.value,
        reviewer=review.reviewer,
        recorded_at=recorded_at,
    )
    if not inserted:
        activity.logger.info(
            "submission_id=%s already recorded; idempotent skip", submission_id
        )
    return ApprovalDecision(
        submission_id=submission_id,
        decision=review.decision,
        reviewer=review.reviewer,
        recorded_at=recorded_at,
    )


@activity.defn
async def send_reminder(submission: SubmissionInput, submission_id: str) -> None:
    activity.logger.info(
        "REMINDER submission_id=%s title=%s submitter=%s -- still awaiting review",
        submission_id,
        submission.title,
        submission.submitter,
    )
