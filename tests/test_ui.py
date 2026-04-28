import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from fastapi.testclient import TestClient

from src.ui import app
from src.models import DecisionType, ReviewerInput, SubmissionInput


client = TestClient(app)


@pytest.mark.asyncio
async def test_get_root_returns_html():
    with patch("src.ui.get_client") as mock_get_client:
        mock_client = AsyncMock()
        mock_client.list_workflows.return_value.__aiter__.return_value = []
        mock_get_client.return_value = mock_client

        response = client.get("/")
        assert response.status_code == 200
        assert "text/html" in response.headers["content-type"]
        assert "Document Approval System" in response.text
        assert "Submit Document" in response.text


@pytest.mark.asyncio
async def test_get_pending_returns_json_array():
    with patch("src.ui.get_client") as mock_get_client:
        mock_client = AsyncMock()
        mock_workflow_1 = MagicMock()
        mock_workflow_1.id = "wf-001"
        mock_workflow_2 = MagicMock()
        mock_workflow_2.id = "wf-002"
        mock_client.list_workflows.return_value.__aiter__.return_value = [
            mock_workflow_1,
            mock_workflow_2,
        ]
        mock_get_client.return_value = mock_client

        response = client.get("/pending")
        assert response.status_code == 200
        data = response.json()
        assert "pending" in data
        assert len(data["pending"]) == 2
        assert "wf-001" in data["pending"]
        assert "wf-002" in data["pending"]


@pytest.mark.asyncio
async def test_post_submission_starts_workflow():
    with patch("src.ui.get_client") as mock_get_client:
        mock_client = AsyncMock()
        mock_handle = AsyncMock()
        mock_client.start_workflow.return_value = mock_handle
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
        assert len(data["workflow_id"]) > 0


@pytest.mark.asyncio
async def test_post_review_sends_signal():
    with patch("src.ui.get_client") as mock_get_client:
        mock_client = AsyncMock()
        mock_handle = AsyncMock()
        mock_client.get_workflow_handle.return_value = mock_handle
        mock_get_client.return_value = mock_client

        review = {
            "decision": "APPROVED",
            "reviewer": "bob@example.com",
        }
        response = client.post("/review/wf-001", json=review)
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "review_submitted"


@pytest.mark.asyncio
async def test_get_root_escapes_xss_in_workflow_id():
    with patch("src.ui.get_client") as mock_get_client:
        mock_client = AsyncMock()
        mock_workflow = MagicMock()
        mock_workflow.id = "wf-001'; alert('xss');//"
        mock_client.list_workflows.return_value.__aiter__.return_value = [
            mock_workflow,
        ]
        mock_get_client.return_value = mock_client

        response = client.get("/")
        assert response.status_code == 200
        assert "text/html" in response.headers["content-type"]
        assert "&quot;" in response.text or "&#x27;" in response.text
        assert "alert('xss')" not in response.text
