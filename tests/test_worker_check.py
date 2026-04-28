import subprocess
import sys


def test_worker_check_flag_prints_workflow_and_activity_names():
    result = subprocess.run(
        [sys.executable, "-m", "src.doc_approval.worker", "--check"],
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0
    assert "DocumentApprovalWorkflow" in result.stdout
    assert "record_approval_decision" in result.stdout

