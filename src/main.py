"""Convenience re-exports.

Production entry points are:
- `python -m src.doc_approval.worker` for the Temporal worker
- `uvicorn src.ui:app` for the HTTP API
"""

from src.doc_approval.activities import record_approval_decision, send_reminder
from src.doc_approval.workflow import DocumentApprovalWorkflow
from src.models import (
    ApprovalDecision,
    DecisionType,
    ReviewerInput,
    SubmissionInput,
    SubmissionStatus,
)
from src.ui import app

__all__ = [
    "ApprovalDecision",
    "DecisionType",
    "DocumentApprovalWorkflow",
    "ReviewerInput",
    "SubmissionInput",
    "SubmissionStatus",
    "app",
    "record_approval_decision",
    "send_reminder",
]
