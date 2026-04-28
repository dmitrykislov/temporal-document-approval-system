from datetime import timedelta
from typing import Any, Optional

from temporalio import workflow
from temporalio.exceptions import ApplicationError

from src.activities import record_approval_decision
from src.models import (
    ApprovalDecision,
    DecisionType,
    ReviewerInput,
    SubmissionInput,
)


@workflow.defn
class DocumentApprovalWorkflow:
    def __init__(self) -> None:
        self.review: Optional[ReviewerInput] = None

    @workflow.run
    async def run(self, submission_input: SubmissionInput) -> ApprovalDecision:
        info: Any = workflow.info()
        submission_id: str = info.workflow_id

        try:
            await workflow.wait_condition(
                lambda: self.review is not None,
                timeout=timedelta(minutes=30),
            )
        except ApplicationError:
            review = ReviewerInput(
                decision=DecisionType.ESCALATED,
                reviewer=None,
            )
        else:
            review: ReviewerInput = self.review

        decision = await workflow.execute_activity(
            record_approval_decision,
            submission_input,
            review,
            submission_id,
            start_to_close_timeout=timedelta(seconds=30),
        )

        return decision

    @workflow.signal
    async def submit_review(self, reviewer_input: ReviewerInput) -> None:
        self.review = reviewer_input
