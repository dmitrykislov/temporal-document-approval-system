import pytest
from datetime import timedelta

from src.approval_workflow import ApprovalWorkflow
from src.models import ApprovalDecision, DecisionType, ReviewerInput, SubmissionInput


@pytest.mark.asyncio
async def test_approval_workflow_signal_within_timeout_returns_approved(workflow_env):
    env, client = workflow_env

    submission = SubmissionInput(
        title="Test Doc",
        submitter="alice@example.com",
        content="Lorem ipsum",
    )

    handle = await client.start_workflow(
        ApprovalWorkflow.run,
        submission,
        id="test-workflow-1",
        task_queue="test",
    )

    await handle.signal(
        ApprovalWorkflow.submit_review,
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
async def test_approval_workflow_timeout_returns_escalated(workflow_env):
    env, client = workflow_env

    submission = SubmissionInput(
        title="Test Doc",
        submitter="alice@example.com",
        content="Lorem ipsum",
    )

    handle = await client.start_workflow(
        ApprovalWorkflow.run,
        submission,
        id="test-workflow-2",
        task_queue="test",
    )

    result = await handle.result()

    assert isinstance(result, ApprovalDecision)
    assert result.decision == DecisionType.ESCALATED
    assert result.reviewer is None
