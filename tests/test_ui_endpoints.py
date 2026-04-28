import pytest
from unittest.mock import AsyncMock, patch
from fastapi.testclient import TestClient

from src.ui import app
from src.models import DecisionType, ReviewerInput, SubmissionInput


client = TestClient(app)


@pytest.mark.asyncio
async def test_ui_post_submission_and_review_hitl_workflow():
    with patch("src.ui.get_client") as mock_get_client:
        mock_client = AsyncMock()
        mock_handle = AsyncMock()
        mock_client.start_workflow.return_value = mock_handle
        mock_client.get_workflow_handle.return_value = mock_handle
        mock_get_client.return_value = mock_client

        submission = {
            "title": "Test Doc",
            "submitter": "alice@example.com",
            "content": "Lorem ipsum",
        }
        response = client.post("/submissions", json=submission)
        assert response.status_code == 200
        data = response.json()
        assert "workflow_id" in data
        workflow_id = data["workflow_id"]

        review = {
            "decision": "APPROVED",
            "reviewer": "bob@example.com",
        }
        response = client.post(f"/review/{workflow_id}", json=review)
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "review_submitted"
