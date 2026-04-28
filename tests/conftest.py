import pytest
from temporalio.testing import WorkflowEnvironment

from src.approval_workflow import ApprovalWorkflow
from src.activities import record_approval_decision


@pytest.fixture
async def workflow_env():
    """Fixture providing WorkflowEnvironment with time-skipping and registered activities."""
    env = await WorkflowEnvironment.start_time_skipping()
    await env.worker_service.worker.activities_for_test(record_approval_decision)
    try:
        async with env.client as client:
            yield env, client
    finally:
        await env.shutdown()
