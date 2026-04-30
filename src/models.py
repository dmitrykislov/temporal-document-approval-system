from __future__ import annotations

from enum import Enum

from pydantic import BaseModel, Field


class DecisionType(str, Enum):
    APPROVED = "APPROVED"
    REJECTED = "REJECTED"
    ESCALATED = "ESCALATED"


class SubmissionInput(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    submitter: str = Field(min_length=3, max_length=200)
    content: str = Field(min_length=1)


class ReviewerInput(BaseModel):
    decision: DecisionType
    reviewer: str | None = None


class ApprovalDecision(BaseModel):
    submission_id: str
    decision: DecisionType
    reviewer: str | None = None
    recorded_at: str


class SubmissionStatus(BaseModel):
    submission_id: str
    title: str
    submitter: str
    review_received: bool
    decision: DecisionType | None = None
    reviewer: str | None = None


class PendingSubmission(BaseModel):
    workflow_id: str
    title: str | None = None
    submitter: str | None = None
    started_at: str | None = None


class DecisionRecord(BaseModel):
    submission_id: str
    title: str
    submitter: str
    decision: DecisionType
    reviewer: str | None = None
    recorded_at: str
