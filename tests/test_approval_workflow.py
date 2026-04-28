import pytest
from datetime import timedelta
from temporalio.testing import WorkflowEnvironment
from temporalio.client import Client

from src.doc_approval.workflow import DocumentApprovalWorkflow
from src.models import ApprovalDecision, DecisionType, ReviewerInput, SubmissionInput
from src.doc_approval.activities import record_approval_decision


@pytest.mark.asyncio
async def test_approval_workflow_signal_within_timeout_returns_approved():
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
                id="test-workflow-1",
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


@pytest.mark.asyncio
async def test_approval_workflow_timeout_returns_escalated():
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
                id="test-workflow-2",
                task_queue="test",
            )

            result = await handle.result()

            assert isinstance(result, ApprovalDecision)
            assert result.decision == DecisionType.ESCALATED
            assert result.reviewer is None
