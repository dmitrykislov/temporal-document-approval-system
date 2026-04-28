import asyncio
import sys
from typing import NoReturn

from temporalio.client import Client
from temporalio.worker import Worker

from src.doc_approval.workflow import DocumentApprovalWorkflow
from src.doc_approval.activities import record_approval_decision


async def main() -> NoReturn:
    client: Client = await Client.connect("localhost:7233")
    worker: Worker = Worker(
        client,
        task_queue="doc-approval",
        workflows=[DocumentApprovalWorkflow],
        activities=[record_approval_decision],
    )
    await worker.run()


if __name__ == "__main__":
    if "--check" in sys.argv:
        workflows: list[str] = [DocumentApprovalWorkflow.__name__]
        activities_list: list[str] = [record_approval_decision.__name__]
        print(f"OK: workflow={workflows[0]}, activities={activities_list[0]}")
        sys.exit(0)
    asyncio.run(main())
