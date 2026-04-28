import asyncio
import sys

from temporalio.client import Client
from temporalio.worker import Worker

from src.approval_workflow import ApprovalWorkflow
from src.activities import record_approval_decision


async def main() -> None:
    if "--check" in sys.argv:
        print("ApprovalWorkflow")
        print("record_approval_decision")
        sys.exit(0)

    client = await Client.connect("localhost:7233")
    worker = Worker(
        client,
        task_queue="doc-approval",
        workflows=[ApprovalWorkflow],
        activities=[record_approval_decision],
    )
    await worker.run()


if __name__ == "__main__":
    asyncio.run(main())
