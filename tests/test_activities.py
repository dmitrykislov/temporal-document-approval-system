import json
import os
import tempfile
from datetime import datetime
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from src.activities import record_approval_decision
from src.models import ApprovalDecision, DecisionType, ReviewerInput, SubmissionInput


@pytest.mark.asyncio
async def test_record_approval_decision_appends_to_jsonl():
    with tempfile.TemporaryDirectory() as tmpdir:
        decisions_file = os.path.join(tmpdir, "decisions.jsonl")

        submission = SubmissionInput(
            title="Test Doc",
            submitter="alice@example.com",
            content="Lorem ipsum",
        )
        review = ReviewerInput(
            decision=DecisionType.APPROVED,
            reviewer="bob@example.com",
        )

        with patch("src.activities.DECISIONS_FILE", decisions_file):
            with patch("src.activities.activity.info") as mock_info:
                mock_activity_info = MagicMock()
                mock_workflow_started = MagicMock()
                mock_workflow_started.timestamp.return_value = 1746950400.0
                mock_activity_info.workflow_run_started_at = mock_workflow_started
                mock_info.return_value = mock_activity_info

                result = await record_approval_decision(
                    submission=submission,
                    review=review,
                    submission_id="sub-001",
                )

        assert result.submission_id == "sub-001"
        assert result.decision == DecisionType.APPROVED
        assert result.reviewer == "bob@example.com"
        assert result.recorded_at == "2025-05-10T12:00:00"

        with open(decisions_file) as f:
            line = f.readline()
            data = json.loads(line)

        assert data["submission_id"] == "sub-001"
        assert data["title"] == "Test Doc"
        assert data["submitter"] == "alice@example.com"
        assert data["content"] == "Lorem ipsum"
        assert data["decision"] == "APPROVED"
        assert data["reviewer"] == "bob@example.com"
        assert data["recorded_at"] == "2025-05-10T12:00:00"


@pytest.mark.asyncio
async def test_record_approval_decision_uses_workflow_timestamp():
    with tempfile.TemporaryDirectory() as tmpdir:
        decisions_file = os.path.join(tmpdir, "decisions.jsonl")

        submission = SubmissionInput(
            title="Doc",
            submitter="user@example.com",
            content="content",
        )
        review = ReviewerInput(
            decision=DecisionType.REJECTED,
            reviewer="reviewer@example.com",
        )

        with patch("src.activities.DECISIONS_FILE", decisions_file):
            with patch("src.activities.activity.info") as mock_info:
                mock_activity_info = MagicMock()
                mock_workflow_started = MagicMock()
                mock_workflow_started.timestamp.return_value = 1700000000.0
                mock_activity_info.workflow_run_started_at = mock_workflow_started
                mock_info.return_value = mock_activity_info

                result = await record_approval_decision(
                    submission=submission,
                    review=review,
                    submission_id="sub-002",
                )

        assert result.recorded_at == "2023-11-15T02:26:40"


@pytest.mark.asyncio
async def test_record_approval_decision_creates_data_directory():
    with tempfile.TemporaryDirectory() as tmpdir:
        data_dir = os.path.join(tmpdir, "data")
        decisions_file = os.path.join(data_dir, "decisions.jsonl")

        submission = SubmissionInput(
            title="Doc",
            submitter="user@example.com",
            content="content",
        )
        review = ReviewerInput(
            decision=DecisionType.APPROVED,
            reviewer="reviewer@example.com",
        )

        with patch("src.activities.DECISIONS_FILE", decisions_file):
            with patch("os.makedirs") as mock_makedirs:
                with patch("src.activities.activity.info") as mock_info:
                    mock_activity_info = MagicMock()
                    mock_workflow_started = MagicMock()
                    mock_workflow_started.timestamp.return_value = 1746950400.0
                    mock_activity_info.workflow_run_started_at = mock_workflow_started
                    mock_info.return_value = mock_activity_info

                    await record_approval_decision(
                        submission=submission,
                        review=review,
                        submission_id="sub-003",
                    )

                mock_makedirs.assert_called_once_with("data", exist_ok=True)


@pytest.mark.asyncio
async def test_record_approval_decision_with_escalation():
    with tempfile.TemporaryDirectory() as tmpdir:
        decisions_file = os.path.join(tmpdir, "decisions.jsonl")

        submission = SubmissionInput(
            title="Escalated Doc",
            submitter="user@example.com",
            content="content",
        )
        review = ReviewerInput(
            decision=DecisionType.ESCALATED,
            reviewer="escalation@example.com",
        )

        with patch("src.activities.DECISIONS_FILE", decisions_file):
            with patch("src.activities.activity.info") as mock_info:
                mock_activity_info = MagicMock()
                mock_workflow_started = MagicMock()
                mock_workflow_started.timestamp.return_value = 1746950400.0
                mock_activity_info.workflow_run_started_at = mock_workflow_started
                mock_info.return_value = mock_activity_info

                result = await record_approval_decision(
                    submission=submission,
                    review=review,
                    submission_id="sub-004",
                )

        assert result.decision == DecisionType.ESCALATED
        assert result.reviewer is None

