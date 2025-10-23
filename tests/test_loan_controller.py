import pytest
from fastapi import status, FastAPI
from fastapi.testclient import TestClient
from unittest.mock import AsyncMock
from uuid import uuid4
import sys
import os
import asyncio

# Ensure top-level folders are in Python path
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

# Correct imports according to your folder structure
from controller.poll_controller import router, storage, rate_limiter
from custom_validation.models import ApplicationStatus

# Create a temporary FastAPI app for testing
app = FastAPI()
app.include_router(router)
client = TestClient(app)


@pytest.fixture(autouse=True)
def mock_dependencies(monkeypatch):
    """
    Auto-mock dependencies before every test.
    """
    # Mock rate limiter dependency to skip real rate limiting
    async def mock_rate_limit_dependency(request, limiter):
        return True

    monkeypatch.setattr("controller.poll_controller.rate_limit_dependency", mock_rate_limit_dependency)

    # Default mock: simulate successful task creation
    storage.create_task = AsyncMock(return_value=uuid4())

    yield


def test_submit_application_success():
    """
    Test successful loan application submission.
    Should return 202 Accepted and task_id + queued status.
    """
    payload = {
        "applicant_name": "John Doe",
        "applicant_income": 55000,
        "amount": 10000,
        "term_months": 12,
        "loan_type": "personal"
    }

    response = client.post("/applications", json=payload)
    assert response.status_code == status.HTTP_202_ACCEPTED
    data = response.json()
    assert "task_id" in data
    assert data["status"] == ApplicationStatus.QUEUED.value


def test_submit_application_invalid_amount():
    """
    Test validation failure when amount exceeds 20000.
    Should return 422 (Unprocessable Entity).
    """
    payload = {
        "applicant_name": "Jane Doe",
        "applicant_income": 60000,
        "amount": 50000,  # too large, triggers model validator
        "term_months": 24,
        "loan_type": "personal"
    }

    response = client.post("/applications", json=payload)
    assert response.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY


def test_submit_application_queue_full(monkeypatch):
    """
    Test when the storage queue is full.
    Should return 503 (Service Unavailable).
    """
    # Mock storage.create_task to raise QueueFull
    monkeypatch.setattr(storage, "create_task", AsyncMock(side_effect=asyncio.QueueFull()))

    payload = {
        "applicant_name": "Mark Smith",
        "applicant_income": 40000,
        "amount": 10000,
        "term_months": 18,
        "loan_type": "personal"
    }

    response = client.post("/applications", json=payload)
    assert response.status_code == status.HTTP_503_SERVICE_UNAVAILABLE
    assert response.json()["detail"] == "Task queue is full"
