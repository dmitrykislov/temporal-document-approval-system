"""Entry point for the Document Approval System.

Imports and assembles all feature components delivered by the project.
The bundler/runtime loads this module first.
"""

from src.models import DecisionType, SubmissionInput, ReviewerInput, ApprovalDecision
from src.doc_approval.activities import record_approval_decision
from src.doc_approval.workflow import DocumentApprovalWorkflow
from src.ui import app

__all__ = [
    "DecisionType",
    "SubmissionInput",
    "ReviewerInput",
    "ApprovalDecision",
    "record_approval_decision",
    "DocumentApprovalWorkflow",
    "app",
]

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)  # type: ignore[no-untyped-call]
