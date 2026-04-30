from __future__ import annotations

import sqlite3
from pathlib import Path

from src.doc_approval.config import DECISIONS_DB

_SCHEMA = """
CREATE TABLE IF NOT EXISTS decisions (
    submission_id TEXT PRIMARY KEY,
    title         TEXT NOT NULL,
    submitter     TEXT NOT NULL,
    content       TEXT NOT NULL,
    decision      TEXT NOT NULL,
    reviewer      TEXT,
    recorded_at   TEXT NOT NULL
);
"""


def _connect(db_path: Path) -> sqlite3.Connection:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(db_path))
    conn.execute(_SCHEMA)
    return conn


def insert_decision(
    submission_id: str,
    title: str,
    submitter: str,
    content: str,
    decision: str,
    reviewer: str | None,
    recorded_at: str,
    db_path: Path | None = None,
) -> bool:
    """Insert a decision row. True on insert, False if the row already existed."""
    target = db_path if db_path is not None else DECISIONS_DB
    with _connect(target) as conn:
        cur = conn.execute(
            """
            INSERT OR IGNORE INTO decisions
                (submission_id, title, submitter, content,
                 decision, reviewer, recorded_at)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (submission_id, title, submitter, content, decision, reviewer, recorded_at),
        )
        return cur.rowcount == 1


def fetch_decision(
    submission_id: str, db_path: Path | None = None
) -> dict[str, object] | None:
    target = db_path if db_path is not None else DECISIONS_DB
    with _connect(target) as conn:
        conn.row_factory = sqlite3.Row
        row = conn.execute(
            "SELECT * FROM decisions WHERE submission_id = ?", (submission_id,)
        ).fetchone()
        return dict(row) if row else None


def list_decisions(
    limit: int = 100, db_path: Path | None = None
) -> list[dict[str, object]]:
    """Return the most recent decisions, newest first."""
    target = db_path if db_path is not None else DECISIONS_DB
    with _connect(target) as conn:
        conn.row_factory = sqlite3.Row
        rows = conn.execute(
            "SELECT * FROM decisions ORDER BY recorded_at DESC LIMIT ?",
            (limit,),
        ).fetchall()
        return [dict(r) for r in rows]
