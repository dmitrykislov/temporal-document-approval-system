from __future__ import annotations

import asyncio
from datetime import timedelta

from temporalio import workflow
from temporalio.common import RetryPolicy

with workflow.unsafe.imports_passed_through():
    from src.doc_approval.activities import record_approval_decision, send_reminder
    from src.doc_approval.config import SEARCH_ATTR_DECISION
    from src.models import (
        ApprovalDecision,
        DecisionType,
        ReviewerInput,
        SubmissionInput,
        SubmissionStatus,
    )

REMINDER_AFTER = timedelta(minutes=15)
ESCALATE_AFTER_REMINDER = timedelta(minutes=15)
TOTAL_TIMEOUT_LEGACY = timedelta(minutes=30)

_RECORD_RETRY = RetryPolicy(
    initial_interval=timedelta(seconds=1),
    backoff_coefficient=2.0,
    maximum_interval=timedelta(seconds=30),
    maximum_attempts=5,
    non_retryable_error_types=["ValueError", "TypeError", "PermissionError"],
)

_REMINDER_RETRY = RetryPolicy(maximum_attempts=3)


@workflow.defn
class DocumentApprovalWorkflow:
    def __init__(self) -> None:
        self.submission: SubmissionInput | None = None
        self.review: ReviewerInput | None = None

    @workflow.run
    async def run(self, submission_input: SubmissionInput) -> ApprovalDecision:
        self.submission = submission_input
        submission_id: str = workflow.info().workflow_id

        review = await self._wait_for_review(submission_input, submission_id)

        workflow.upsert_search_attributes(
            {SEARCH_ATTR_DECISION: [review.decision.value]}
        )

        decision = await workflow.execute_activity(
            record_approval_decision,
            args=[
                submission_input,
                review,
                submission_id,
                workflow.now().isoformat(),
            ],
            start_to_close_timeout=timedelta(seconds=30),
            retry_policy=_RECORD_RETRY,
        )
        return decision

    async def _wait_for_review(
        self, submission: SubmissionInput, submission_id: str
    ) -> ReviewerInput:
        if workflow.patched("reminder-timer-v1"):
            try:
                await workflow.wait_condition(
                    lambda: self.review is not None, timeout=REMINDER_AFTER
                )
                assert self.review is not None
                return self.review
            except asyncio.TimeoutError:
                pass

            await workflow.execute_activity(
                send_reminder,
                args=[submission, submission_id],
                start_to_close_timeout=timedelta(seconds=10),
                retry_policy=_REMINDER_RETRY,
            )

            try:
                await workflow.wait_condition(
                    lambda: self.review is not None,
                    timeout=ESCALATE_AFTER_REMINDER,
                )
                assert self.review is not None
                return self.review
            except asyncio.TimeoutError:
                return ReviewerInput(decision=DecisionType.ESCALATED, reviewer=None)

        # Legacy single-window behaviour for in-flight pre-patch workflows.
        try:
            await workflow.wait_condition(
                lambda: self.review is not None, timeout=TOTAL_TIMEOUT_LEGACY
            )
            assert self.review is not None
            return self.review
        except asyncio.TimeoutError:
            return ReviewerInput(decision=DecisionType.ESCALATED, reviewer=None)

    @workflow.signal
    async def submit_review(self, reviewer_input: ReviewerInput) -> None:
        if self.review is None:
            self.review = reviewer_input
        else:
            workflow.logger.info(
                "Ignoring duplicate submit_review signal; first decision wins"
            )

    @workflow.query
    def status(self) -> SubmissionStatus:
        sub = self.submission
        return SubmissionStatus(
            submission_id=workflow.info().workflow_id,
            title=sub.title if sub else "",
            submitter=sub.submitter if sub else "",
            review_received=self.review is not None,
            decision=self.review.decision if self.review else None,
            reviewer=self.review.reviewer if self.review else None,
        )
