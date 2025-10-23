from __future__ import annotations
import asyncio
from typing import Dict, Optional
from uuid import UUID, uuid4
from datetime import datetime, timedelta
from custom_validation.models import ApplicationRecord, LoanApplicationIn, ApplicationStatus
import logging
logger = logging.getLogger(__name__)

class InMemoryStorage:
    """Thread-safe async in-memory store + queue + per-task events."""
    def __init__(self, max_queue_size: int = 100) -> None:
        '''
        self._tasks is a dictionary with UUD as key and Application Record object ex :Dict[UUID, ApplicationRecord]
        self._events is a dictionary with UUD as key and Event as objectex :: Dict[UUID, asyncio.Event]
        self._expiry is a dictionary with uuid and time stamp Dict[UUID, datetime]
        '''
        self._tasks = {}
        self._events = {}
        self.queue = asyncio.Queue(maxsize=max_queue_size)
        self._lock = asyncio.Lock()
        self._expiry = {}

    async def create_task(self, data: LoanApplicationIn):
        logger.info("Inside Create task module")
        async with self._lock:
            # 128 bit pure random number
            task_id = uuid4()
            rec = ApplicationRecord(
                id=task_id,
                created_at=datetime.utcnow(),
                data=data,
                status=ApplicationStatus.QUEUED,
            )
            self._tasks[task_id] = rec
            self._events[task_id] = asyncio.Event()
            # enqueue - may raise QueueFull
            print("Tasks added",self._tasks)
            print("Tasks Size",len(self._tasks))
            print("Events added",self._events)
            print("Events size",len(self._events))
            self.queue.put_nowait(task_id)
            print("Queue",self.queue)
            return task_id

    async def get(self, task_id: UUID) -> Optional[ApplicationRecord]:
        # no lock for read (eventual consistency ok)
        return self._tasks.get(task_id)

    async def set_status(self, task_id: UUID, status: ApplicationStatus,
                         result: Optional[dict] = None,
                         error: Optional[str] = None,
                         terminal_ttl_minutes: int = 10) -> None:
        async with self._lock:
            rec = self._tasks.get(task_id)
            if rec is None:
                return
            rec.status = status
            rec.result = result
            rec.error = error
            # notify pollers
            ev = self._events.get(task_id)
            if ev and not ev.is_set():
                ev.set()
            # create fresh event for future changes
            self._events[task_id] = asyncio.Event()
            # schedule expiry if terminal
            if status in (ApplicationStatus.APPROVED, ApplicationStatus.REJECTED,
                          ApplicationStatus.FAILED, ApplicationStatus.CANCELLED):
                self._expiry[task_id] = datetime.utcnow() + timedelta(minutes=terminal_ttl_minutes)

    async def wait_for_change(self, task_id: UUID, timeout: float = 10.0) -> Optional[ApplicationRecord]:
        ev = self._events.get(task_id)
        if ev is None:
            return None
        try:
            await asyncio.wait_for(ev.wait(), timeout)
        except asyncio.TimeoutError:
            pass
        return self._tasks.get(task_id)

    async def cancel(self, task_id: UUID) -> bool:
        async with self._lock:
            rec = self._tasks.get(task_id)
            if rec is None:
                return False
            # Only allow cancelling queued or processing
            if rec.status : #in (ApplicationStatus.QUEUED, ApplicationStatus.PROCESSING):
                rec.status = ApplicationStatus.CANCELLED
                rec.error = "Cancelled by user"
                # notify
                ev = self._events.get(task_id)
                if ev and not ev.is_set():
                    ev.set()
                self._events[task_id] = asyncio.Event()
                # mark expiry
                self._expiry[task_id] = datetime.utcnow() + timedelta(minutes=10)
                return True
            return False

    async def list_tasks(self, status, limit):
        print("Inside getting list of tasks %s %s" % (status, limit))
        tasks = list(self._tasks.values())
        if status is not None:
            tasks = [t for t in tasks if t.status == status]
        tasks.sort(key=lambda r: r.created_at, reverse=True)
        print(len(tasks))
        print(tasks[:limit])
        return tasks[:limit]

    async def cleanup_loop(self):
        """Run in background to delete expired tasks."""
        while True:
            await asyncio.sleep(30)
            now = datetime.utcnow()
            async with self._lock:
                expired = [tid for tid, exp in self._expiry.items() if exp <= now]
                for tid in expired:
                    self._tasks.pop(tid, None)
                    self._events.pop(tid, None)
                    self._expiry.pop(tid, None)