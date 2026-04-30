from pathlib import Path

from src.doc_approval.audit import fetch_decision, insert_decision


def test_insert_decision_returns_true_on_first_insert(tmp_path: Path):
    db = tmp_path / "audit.db"
    inserted = insert_decision(
        submission_id="wf-1",
        title="t",
        submitter="alice",
        content="c",
        decision="APPROVED",
        reviewer="bob",
        recorded_at="2026-04-29T00:00:00",
        db_path=db,
    )
    assert inserted is True


def test_insert_decision_idempotent_on_same_submission_id(tmp_path: Path):
    db = tmp_path / "audit.db"
    args = {
        "submission_id": "wf-2",
        "title": "t",
        "submitter": "alice",
        "content": "c",
        "decision": "APPROVED",
        "reviewer": "bob",
        "recorded_at": "2026-04-29T00:00:00",
        "db_path": db,
    }
    assert insert_decision(**args) is True
    # Even if other fields drift, INSERT OR IGNORE preserves the original row.
    second = insert_decision(
        **{**args, "decision": "REJECTED", "reviewer": "carol"}
    )
    assert second is False
    row = fetch_decision("wf-2", db_path=db)
    assert row is not None
    assert row["decision"] == "APPROVED"
    assert row["reviewer"] == "bob"


def test_fetch_decision_returns_none_for_unknown(tmp_path: Path):
    db = tmp_path / "audit.db"
    assert fetch_decision("nope", db_path=db) is None


def test_list_decisions_returns_newest_first(tmp_path: Path):
    from src.doc_approval.audit import insert_decision, list_decisions

    db = tmp_path / "audit.db"
    insert_decision(
        submission_id="wf-old",
        title="t1",
        submitter="alice",
        content="c",
        decision="APPROVED",
        reviewer="bob",
        recorded_at="2026-04-29T10:00:00",
        db_path=db,
    )
    insert_decision(
        submission_id="wf-new",
        title="t2",
        submitter="alice",
        content="c",
        decision="REJECTED",
        reviewer="carol",
        recorded_at="2026-04-29T11:00:00",
        db_path=db,
    )
    rows = list_decisions(db_path=db)
    assert [r["submission_id"] for r in rows] == ["wf-new", "wf-old"]


def test_list_decisions_respects_limit(tmp_path: Path):
    from src.doc_approval.audit import insert_decision, list_decisions

    db = tmp_path / "audit.db"
    for i in range(5):
        insert_decision(
            submission_id=f"wf-{i}",
            title=f"t{i}",
            submitter="alice",
            content="c",
            decision="APPROVED",
            reviewer="bob",
            recorded_at=f"2026-04-29T1{i}:00:00",
            db_path=db,
        )
    assert len(list_decisions(limit=2, db_path=db)) == 2
