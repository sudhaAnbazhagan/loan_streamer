from __future__ import annotations
from abc import ABC, abstractmethod
from custom_validation.models import LoanApplicationIn
from exceptions.exceptions import TaskFailedError
import asyncio
from typing import Dict, Any
from datetime import datetime
import logging
logger = logging.getLogger(__name__)


class BaseProcessor(ABC):
    def __init__(self, application: LoanApplicationIn) -> None:
        self.app = application

    @abstractmethod
    async def process(self) -> Dict[str, Any]:
        """Process and return result dict, or raise TaskFailedError on predictable failure."""
        raise NotImplementedError


class PersonalLoanProcessor(BaseProcessor):
    async def process(self) -> Dict[str, Any]:
        # simple simulated scoring
        await asyncio.sleep(1)  # validation
        dti = self.app.amount / max(1.0, self.app.applicant_income)
        if dti > 6:
            raise TaskFailedError("High debt-to-income ratio")
        await asyncio.sleep(1)
        approved = self.app.applicant_income > (self.app.amount / 2)
        return {"approved": approved, "score": 700 if approved else 520, "processed_at": datetime.utcnow().isoformat()}


class MortgageProcessor(BaseProcessor):
    async def process(self) -> Dict[str, Any]:
        await asyncio.sleep(2)
        match self.app.term_months:
            case t if t > 480:
                raise TaskFailedError("Term too long")
            case _:
                pass
        approved = self.app.applicant_income * 4 >= self.app.amount
        await asyncio.sleep(1)
        return {"approved": approved, "score": 680 if approved else 450, "processed_at": datetime.utcnow().isoformat()}


class AutoLoanProcessor(BaseProcessor):
    async def process(self) -> Dict[str, Any]:
        await asyncio.sleep(1)
        approved = self.app.applicant_income * 2 >= self.app.amount
        return {"approved": approved, "score": 660 if approved else 430, "processed_at": datetime.utcnow().isoformat()}