"""Verified 40% grade findings: permissions, transactions, Sentry."""

from __future__ import annotations

import os
import sqlite3
import stat
from pathlib import Path

import pytest

from promptbook import observability
from promptbook.store import init_db, insert_row, mutation


@pytest.mark.skipif(os.name == "nt", reason="POSIX file modes only")
def test_database_file_is_owner_only(tmp_path: Path) -> None:
    path = tmp_path / "company.db"
    conn = init_db(str(path))
    conn.close()
    assert stat.S_IMODE(path.stat().st_mode) == 0o600


def test_failed_mutation_rolls_back_every_row(db: sqlite3.Connection) -> None:
    with pytest.raises(RuntimeError, match="boom"), mutation(db, "sam"):
        insert_row(db, "patrons", {"code": "PAT-ROLL", "name": "Rollback"})
        raise RuntimeError("boom")
    count = db.execute("SELECT COUNT(*) FROM patrons WHERE code = 'PAT-ROLL'").fetchone()[0]
    assert count == 0


def test_nested_mutation_savepoint_keeps_outer_work(db: sqlite3.Connection) -> None:
    with mutation(db, "sam"):
        insert_row(db, "patrons", {"code": "PAT-OUTER", "name": "Outer"})
        with pytest.raises(RuntimeError, match="inner"), mutation(db, "sam"):
            insert_row(db, "patrons", {"code": "PAT-INNER", "name": "Inner"})
            raise RuntimeError("inner")
    codes = [
        row[0]
        for row in db.execute("SELECT code FROM patrons WHERE code LIKE 'PAT-%' ORDER BY code")
    ]
    assert codes == ["PAT-OUTER"]


def test_sentry_init_only_with_dsn(monkeypatch: pytest.MonkeyPatch) -> None:
    calls: list[dict[str, object]] = []
    monkeypatch.setattr(observability.sentry_sdk, "init", lambda **kwargs: calls.append(kwargs))
    assert observability.init_error_tracking("https://example.invalid/1") is True
    assert calls == [{"dsn": "https://example.invalid/1", "traces_sample_rate": 0.0}]
