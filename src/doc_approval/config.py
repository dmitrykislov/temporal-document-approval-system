import os
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parent.parent.parent

DATA_DIR: Path = Path(
    os.getenv("DOC_APPROVAL_DATA_DIR", str(_REPO_ROOT / "data"))
).resolve()
DECISIONS_DB: Path = DATA_DIR / "decisions.db"

TEMPORAL_TARGET: str = os.getenv("TEMPORAL_TARGET", "localhost:7233")
TEMPORAL_NAMESPACE: str = os.getenv("TEMPORAL_NAMESPACE", "default")
TASK_QUEUE: str = os.getenv("TEMPORAL_TASK_QUEUE", "doc-approval")

WORKFLOW_TYPE: str = "DocumentApprovalWorkflow"

SEARCH_ATTR_SUBMITTER: str = "SubmissionSubmitter"
SEARCH_ATTR_TITLE: str = "SubmissionTitle"
SEARCH_ATTR_DECISION: str = "SubmissionDecision"

CORS_ORIGINS: list[str] = os.getenv(
    "CORS_ORIGINS", "http://localhost:3000,http://localhost:5173"
).split(",")
