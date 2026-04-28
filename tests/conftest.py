import pytest
from temporalio.testing import WorkflowEnvironment

from src.activities import record_approval_decision
from src.approval_workflow import ApprovalWorkflow


@pytest.fixture
async def workflow_env():
    async with await WorkflowEnvironment.start_time_skipping() as env:
        async with env.client as client:
            await env.worker_service.worker.register_workflow(ApprovalWorkflow)
            await env.worker_service.worker.activities_for_test(
                record_approval_decision
            )
            yield env, client
