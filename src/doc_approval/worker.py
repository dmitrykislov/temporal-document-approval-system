import asyncio
import sys
from typing import NoReturn

from temporalio.client import Client
from temporalio.worker import Worker

from src.doc_approval.workflow import DocumentApprovalWorkflow
from src.doc_approval.activities import record_approval_decision


async def main() -> NoReturn:
    if "--check" in sys.argv:
        print("DocumentApprovalWorkflow")
        print("record_approval_decision")
        sys.exit(0)

    client: Client = await Client.connect("localhost:7233")
    worker: Worker = Worker(
        client,
        task_queue="doc-approval",
        workflows=[DocumentApprovalWorkflow],
        activities=[record_approval_decision],
    )
    await worker.run()


if __name__ == "__main__":
    asyncio.run(main())
