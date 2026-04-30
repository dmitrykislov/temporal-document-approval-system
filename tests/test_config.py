import importlib

import src.doc_approval.config as config_module


def test_data_dir_overrides_via_env(monkeypatch, tmp_path):
    monkeypatch.setenv("DOC_APPROVAL_DATA_DIR", str(tmp_path))
    monkeypatch.setenv("TEMPORAL_TARGET", "remote-temporal:7233")
    monkeypatch.setenv("TEMPORAL_TASK_QUEUE", "custom-queue")
    monkeypatch.setenv("CORS_ORIGINS", "https://example.com,https://other.com")
    reloaded = importlib.reload(config_module)
    try:
        assert tmp_path.resolve() == reloaded.DATA_DIR
        assert (tmp_path.resolve() / "decisions.db") == reloaded.DECISIONS_DB
        assert reloaded.TEMPORAL_TARGET == "remote-temporal:7233"
        assert reloaded.TASK_QUEUE == "custom-queue"
        assert reloaded.CORS_ORIGINS == ["https://example.com", "https://other.com"]
    finally:
        importlib.reload(config_module)
