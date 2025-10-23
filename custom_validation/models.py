from __future__ import annotations
from pydantic import BaseModel, Field, validator
from uuid import UUID, uuid4
from enum import Enum
from typing import Any, Dict, Optional
from datetime import datetime
import logging

# Configure logger with timestamp
logger = logging.getLogger(__name__)
handler = logging.StreamHandler()
formatter = logging.Formatter(
    "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
handler.setFormatter(formatter)
if not logger.handlers:
    logger.addHandler(handler)
logger.setLevel(logging.INFO)


class ApplicationStatus(str, Enum):
    """
    Enum representing possible statuses of a loan application.
    """
    QUEUED = "queued"
    PROCESSING = "processing"
    APPROVED = "approved"
    REJECTED = "rejected"
    FAILED = "failed"
    CANCELLED = "cancelled"


class LoanApplicationIn(BaseModel):
    """
    Represents input data for a new loan application request.
    """
    applicant_name: str = Field(..., min_length=1, description="Name of the applicant.")
    applicant_income: float = Field(..., ge=0, description="Monthly or annual income of the applicant.")
    amount: float = Field(..., gt=0, description="Requested loan amount.")
    term_months: int = Field(..., gt=0, description="Loan term in months.")
    loan_type: str = Field("personal", description="Type of loan, e.g., personal, home, auto.")
    metadata: Optional[Dict[str, Any]] = Field(None, description="Optional additional data about the loan.")

    @validator("loan_type")
    def set_loan_type(cls, v: str) -> str:
        """
        Validates and normalizes the loan type field.
        Converts the input to lowercase and strips whitespace.
        """
        logger.info("Validating loan_type field")
        cleaned = v.strip().lower()
        logger.info(f"Normalized loan_type: '{cleaned}'")
        return cleaned

    @validator("amount")
    def validate_amount(cls, v):
        """
        Validates the loan amount.
        Ensures the amount is not excessively large.
        """
        logger.info(f"Validating loan amount: {v}")
        v = float(v)
        if v and v > 20000:
            logger.error(f"Validation failed: amount too large ({v})")
            raise ValueError("Amount too large. Maximum allowed is 20,000.")
        logger.info(f"Loan amount validated successfully: {v}")
        return v


class ApplicationRecord(BaseModel):
    """
    Represents a record of a processed loan application.
    Includes metadata such as status, results, and any error messages.
    """
    id: UUID = Field(default_factory=uuid4, description="Unique identifier for the application.")
    created_at: datetime = Field(default_factory=datetime.utcnow, description="Timestamp when the application was created.")
    data: LoanApplicationIn = Field(..., description="The original loan application data.")
    status: ApplicationStatus = Field(..., description="Current status of the application.")
    result: Optional[Dict[str, Any]] = Field(None, description="Result or decision data for the application.")
    error: Optional[str] = Field(None, description="Error message if application processing failed.")

    def log_creation(self):
        """
        Logs when a new application record is created.
        """
        logger.info(
            f"ApplicationRecord created with ID {self.id} at {self.created_at.isoformat()} "
            f"with status '{self.status}'."
        )

    def log_status_update(self, new_status: ApplicationStatus):
        """
        Logs when the application status is updated.
        """
        logger.info(
            f"Application {self.id} status updated from '{self.status}' to '{new_status}'."
        )
        self.status = new_status

    def log_error(self, error_msg: str):
        """
        Logs an error message for the application.
        """
        logger.error(f"Application {self.id} encountered error: {error_msg}")
        self.error = error_msg