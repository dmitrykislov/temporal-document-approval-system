from __future__ import annotations

from enum import Enum
from typing import Optional

from pydantic import BaseModel


class DecisionType(str, Enum):
    APPROVED = "APPROVED"
    REJECTED = "REJECTED"
    ESCALATED = "ESCALATED"


class SubmissionInput(BaseModel):
    title: str
    submitter: str
    content: str


class ReviewerInput(BaseModel):
    decision: DecisionType
    reviewer: str


class ApprovalDecision(BaseModel):
    submission_id: str
    decision: DecisionType
    reviewer: Optional[str]
    recorded_at: str
