from fastapi import APIRouter, Depends, HTTPException, status, Query, Request
from uuid import UUID
import asyncio
import datetime
from typing import Optional

from custom_validation.models import LoanApplicationIn, ApplicationStatus
from logics.storage import InMemoryStorage
from logics.rate_limiter import RateLimiter, rate_limit_dependency
from config.logger_settings import LOG_SETTINGS
import logging

logger = logging.getLogger(__name__)
router = APIRouter()

# Shared runtime services
storage = InMemoryStorage(max_queue_size=100)
rate_limiter = RateLimiter(max_requests=10, window_seconds=60)


@router.post("/applications", status_code=status.HTTP_202_ACCEPTED)
async def submit_application(payload: LoanApplicationIn, request: Request):
    """
    Submit a new loan application.

    This endpoint accepts a loan application payload and queues it for processing.
    Returns a unique task ID and status.

    Args:
        payload (LoanApplicationIn): Loan application input data.
        request (Request): Incoming HTTP request for rate limiting and context.

    Returns:
        dict: JSON with task_id and initial status (queued).
    """
    entry_time = datetime.datetime.now().isoformat()
    logger.info(f"[{entry_time}] ENTER: submit_application() - applicant={payload.applicant_name}")

    await rate_limit_dependency(request, rate_limiter)
    try:
        task_id = await storage.create_task(payload)
    except asyncio.QueueFull:
        logger.error("Task queue is full while submitting application")
        raise HTTPException(status_code=503, detail="Task queue is full")

    exit_time = datetime.datetime.now().isoformat()
    logger.info(f"[{exit_time}] EXIT: submit_application() - task_id={task_id}")
    return {"task_id": str(task_id), "status": ApplicationStatus.QUEUED.value}


@router.get("/applications/{task_id}")
async def get_status(
        task_id: UUID,
        wait: Optional[bool] = Query(False),
        timeout: float = Query(10.0),
        request: Request = None,
):
    """
    Retrieve the status of a specific loan application.

    Optionally waits for the status to change if 'wait' parameter is True.

    Args:
        task_id (UUID): Unique identifier of the loan application.
        wait (bool, optional): Whether to wait for status changes. Defaults to False.
        timeout (float, optional): Wait timeout in seconds. Defaults to 10.0.
        request (Request, optional): HTTP request context for rate limiting.

    Returns:
        dict: Application status, creation time, result, and error if any.
    """
    entry_time = datetime.datetime.now().isoformat()
    logger.info(f"[{entry_time}] ENTER: get_status() - task_id={task_id}")

    await rate_limit_dependency(request, rate_limiter)
    rec = await storage.get(task_id)
    if rec is None:
        logger.warning(f"Task not found for ID: {task_id}")
        raise HTTPException(status_code=404, detail="Task not found")

    if wait and rec.status == ApplicationStatus.PROCESSING:
        rec = await storage.wait_for_change(task_id, timeout=timeout)

    response = {
        "id": str(rec.id),
        "created_at": rec.created_at.isoformat(),
        "status": rec.status.value,
        "result": rec.result,
        "error": rec.error,
    }

    exit_time = datetime.datetime.now().isoformat()
    logger.info(f"[{exit_time}] EXIT: get_status() - task_id={task_id}, status={rec.status.value}")
    return response


@router.get("/applications")
async def list_applications(
        status: Optional[ApplicationStatus] = None,
        limit: int = Query(50, ge=1, le=200),
        request: Request = None,
):
    """
    List all loan applications currently in the system.

    Can be filtered by status and limited by a maximum count.

    Args:
        status (ApplicationStatus, optional): Filter applications by a specific status.
        limit (int, optional): Max number of records to return (default=50, range 1–200).
        request (Request, optional): HTTP request for rate limiting.

    Returns:
        dict: A count and a list of applications with id, timestamp, status, and result.
    """
    entry_time = datetime.datetime.now().isoformat()
    logger.info(f"[{entry_time}] ENTER: list_applications() - filter_status={status}, limit={limit}")

    tasks = await storage.list_tasks(status=status, limit=limit)
    response = {
        "count": len(tasks),
        "applications": [
            {
                "id": str(t.id),
                "created_at": t.created_at.isoformat(),
                "status": t.status.value,
                "result": t.result,
            }
            for t in tasks
        ],
    }

    exit_time = datetime.datetime.now().isoformat()
    logger.info(f"[{exit_time}] EXIT: list_applications() - returned {len(tasks)} tasks")
    return response


@router.put("/applications/{task_id}")
async def cancel_task(task_id: UUID, request: Request = None):
    """
    Cancel a queued or processing loan application.

    This performs a 'soft delete' by changing the status to 'cancelled'
    rather than physically removing the record.

    Args:
        task_id (UUID): Unique identifier of the loan application to cancel.
        request (Request, optional): HTTP request for rate limiting.

    Returns:
        dict: Updated task ID and new status.
    """
    entry_time = datetime.datetime.now().isoformat()
    logger.info(f"[{entry_time}] ENTER: cancel_task() - task_id={task_id}")

    await rate_limit_dependency(request, rate_limiter)
    ok = await storage.cancel(task_id)
    if not ok:
        logger.error(f"Failed to cancel task_id={task_id} (invalid state or not found)")
        raise HTTPException(status_code=400, detail="Cannot cancel task in its current state or not found")

    exit_time = datetime.datetime.now().isoformat()
    logger.info(f"[{exit_time}] EXIT: cancel_task() - task_id={task_id} cancelled successfully")
    return {"id": str(task_id), "status": ApplicationStatus.CANCELLED.value}
