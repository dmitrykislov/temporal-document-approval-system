import os
import tempfile
from pathlib import Path

# IMPORTANT: route the audit DB to a tmpdir BEFORE any src.* import.
_TMP = Path(tempfile.mkdtemp(prefix="doc-approval-tests-"))
os.environ["DOC_APPROVAL_DATA_DIR"] = str(_TMP)
