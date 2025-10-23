from logics.processors import BaseProcessor, PersonalLoanProcessor, MortgageProcessor, AutoLoanProcessor
from custom_validation.models import LoanApplicationIn
import logging
logger = logging.getLogger(__name__)

def get_processor(application: LoanApplicationIn) -> BaseProcessor:
    t = application.loan_type
    match t:
        case "personal":
            return PersonalLoanProcessor(application)
        case "mortgage":
            return MortgageProcessor(application)
        case "auto":
            return AutoLoanProcessor(application)
        case _:
            # default fallback keeps code resilient when new types arrive
            return PersonalLoanProcessor(application)