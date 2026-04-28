import pytest
from temporalio.testing import WorkflowEnvironment

from src.doc_approval.workflow import DocumentApprovalWorkflow
from src.models import ApprovalDecision, DecisionType, ReviewerInput, SubmissionInput
from src.doc_approval.activities import record_approval_decision


@pytest.mark.asyncio
async def test_workflow_approve_signal_before_timeout():
    async with await WorkflowEnvironment.start_time_skipping() as env:
        async with env.client as client:
            await env.worker_service.worker.activities_for_test(
                record_approval_decision
            )

            submission = SubmissionInput(
                title="Test Doc",
                submitter="alice@example.com",
                content="Lorem ipsum",
            )

            handle = await client.start_workflow(
                DocumentApprovalWorkflow.run,
                submission,
                id="test-approve-1",
                task_queue="test",
            )

            await handle.signal(
                DocumentApprovalWorkflow.submit_review,
                ReviewerInput(
                    decision=DecisionType.APPROVED,
                    reviewer="bob@example.com",
                ),
            )

            result = await handle.result()

            assert isinstance(result, ApprovalDecision)
            assert result.decision == DecisionType.APPROVED
            assert result.reviewer == "bob@example.com"
