from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Optional


class DecisionType(str, Enum):
    APPROVED = "APPROVED"
    REJECTED = "REJECTED"
    ESCALATED = "ESCALATED"


@dataclass
class SubmissionInput:
    title: str
    submitter: str
    content: str


@dataclass
class ReviewerInput:
    decision: DecisionType
    reviewer: str


@dataclass
class ApprovalDecision:
    submission_id: str
    decision: DecisionType
    reviewer: Optional[str]
    recorded_at: str
