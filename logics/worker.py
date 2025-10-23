from __future__ import annotations
import asyncio
from typing import List
from uuid import UUID
from logics.storage import InMemoryStorage
from logics.factory import get_processor
from custom_validation.models import ApplicationStatus
from exceptions.exceptions import TaskFailedError
import logging
logger = logging.getLogger(__name__)


async def _process_task(task_id: UUID, storage: InMemoryStorage):
    print("inside process task")
    rec = await storage.get(task_id)
    if rec is None:
        return
    # if cancelled already, skip
    if rec.status == ApplicationStatus.CANCELLED:
        return
    await storage.set_status(task_id, ApplicationStatus.PROCESSING)
    try:
        print("inside set status")
        processor = get_processor(rec.data)
        result = await processor.process()
        # approval decision handling
        approved = bool(result.get("approved"))
        await storage.set_status(task_id, ApplicationStatus.APPROVED if approved else ApplicationStatus.REJECTED, result=result)
    except TaskFailedError as ex:
        logger.info("Task %s failed: %s", task_id, ex)
        await storage.set_status(task_id, ApplicationStatus.FAILED, error=str(ex))
    except asyncio.CancelledError:
        logger.info("Worker cancelled while processing %s", task_id)
        await storage.set_status(task_id, ApplicationStatus.CANCELLED, error="processing cancelled")
        raise
    except Exception as ex:
        logger.exception("Unexpected error processing %s", task_id)
        await storage.set_status(task_id, ApplicationStatus.FAILED, error=str(ex))


async def worker_loop(name: str, storage: InMemoryStorage, shutdown_event: asyncio.Event) -> None:
    print("inside worker pool")
    """Continuously pull from queue and process tasks until shutdown_event set."""
    while not shutdown_event.is_set():
        try:
            task_id = await asyncio.wait_for(storage.queue.get(), timeout=1.0)
        except asyncio.TimeoutError:
            continue
        try:
            # skip if task disappeared or already cancelled
            rec = await storage.get(task_id)
            if rec is None or rec.status == ApplicationStatus.CANCELLED:
                storage.queue.task_done()
                continue
            await _process_task(task_id, storage)
        finally:
            storage.queue.task_done()


async def start_worker_pool(storage: InMemoryStorage, concurrency: int = 5):
    print("inside start worker pool")
    shutdown_event = asyncio.Event()
    tasks: List[asyncio.Task] = []
    for i in range(concurrency):
        t = asyncio.create_task(worker_loop(f"worker-{i}", storage, shutdown_event))
        tasks.append(t)
    # return control handles for graceful shutdown
    return shutdown_event, tasks