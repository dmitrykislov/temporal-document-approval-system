import subprocess
import sys
from pathlib import Path


def test_worker_check_flag_exits_zero():
    repo_root = Path(__file__).resolve().parent.parent
    result = subprocess.run(
        [sys.executable, "-m", "src.doc_approval.worker", "--check"],
        cwd=repo_root,
        capture_output=True,
        text=True,
        timeout=20,
    )
    assert result.returncode == 0, result.stderr
    assert "DocumentApprovalWorkflow" in result.stdout
    assert "record_approval_decision" in result.stdout
    assert "send_reminder" in result.stdout
