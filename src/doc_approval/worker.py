from __future__ import annotations

import asyncio
import contextlib
import logging
import signal
import sys

from temporalio.client import Client
from temporalio.worker import Worker

from src.doc_approval.activities import record_approval_decision, send_reminder
from src.doc_approval.config import TASK_QUEUE, TEMPORAL_NAMESPACE, TEMPORAL_TARGET
from src.doc_approval.converter import pydantic_data_converter
from src.doc_approval.search_attrs import ensure_registered
from src.doc_approval.workflow import DocumentApprovalWorkflow

log = logging.getLogger(__name__)


async def main() -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s %(message)s",
    )

    client: Client = await Client.connect(
        TEMPORAL_TARGET,
        namespace=TEMPORAL_NAMESPACE,
        data_converter=pydantic_data_converter,
    )
    await ensure_registered(client)

    worker = Worker(
        client,
        task_queue=TASK_QUEUE,
        workflows=[DocumentApprovalWorkflow],
        activities=[record_approval_decision, send_reminder],
    )

    stop_event = asyncio.Event()
    loop = asyncio.get_running_loop()
    # Windows compatibility: add_signal_handler raises NotImplementedError on
    # ProactorEventLoop. We ignore that — our runtime is Linux/Docker.
    with contextlib.suppress(NotImplementedError):
        for sig in (signal.SIGINT, signal.SIGTERM):
            loop.add_signal_handler(sig, stop_event.set)

    log.info(
        "Worker started: target=%s namespace=%s task_queue=%s",
        TEMPORAL_TARGET, TEMPORAL_NAMESPACE, TASK_QUEUE,
    )
    async with worker:
        await stop_event.wait()
    log.info("Worker shut down cleanly")


def _check() -> None:
    workflows = [DocumentApprovalWorkflow.__name__]
    activities = [record_approval_decision.__name__, send_reminder.__name__]
    print(f"OK: workflow={workflows[0]}, activities={','.join(activities)}")


if __name__ == "__main__":
    if "--check" in sys.argv:
        _check()
        sys.exit(0)
    asyncio.run(main())
