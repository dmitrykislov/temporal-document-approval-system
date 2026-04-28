import pytest
from datetime import timedelta
from temporalio.testing import WorkflowEnvironment

from src.doc_approval.workflow import DocumentApprovalWorkflow
from src.models import ApprovalDecision, DecisionType, SubmissionInput
from src.doc_approval.activities import record_approval_decision


@pytest.mark.asyncio
async def test_workflow_timeout_escalates_after_30_minutes():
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
                id="test-timeout-1",
                task_queue="test",
            )

            await env.sleep(timedelta(minutes=30))

            result = await handle.result()

            assert isinstance(result, ApprovalDecision)
            assert result.decision == DecisionType.ESCALATED
            assert result.reviewer is None
