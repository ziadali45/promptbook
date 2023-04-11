"""Foundation modules: time, observability, store, errors."""

from __future__ import annotations

import os
import sqlite3
import stat
from pathlib import Path

import pytest
from conftest import raises_code
from promptbook import observability
from promptbook.errors import conflict, not_found, validation
from promptbook.health import health_report
from promptbook.store import (
    apply_migrations,
    connect,
    init_db,
    integrity_ok,
    mutation,
    require_database,
    schema_version,
)
from promptbook.timeutil import now_stamp, parse_date, parse_time, parse_window
from promptbook.validation import require_stale_days


def test_timeutil_refusals() -> None:
    assert parse_date("on", "2027-03-01").isoformat() == "2027-03-01"
    with raises_code("on_invalid"):
        parse_date("on", "01/03/2027")
    with raises_code("on_invalid"):
        parse_date("on", 20270301)  # type: ignore[arg-type]
    assert parse_time("at", "9:05") == "09:05"
    for bad in ("24:00", "12:60", "noon", "12", "aa:bb"):
        with raises_code("at_invalid"):
            parse_time("at", bad)
    with raises_code("at_invalid"):
        parse_time("at", None)  # type: ignore[arg-type]
    start, end = parse_window("2027-03-01", "2027-03-31")
    assert (end - start).days == 30
    with raises_code("window_inverted"):
        parse_window("2027-03-31", "2027-03-01")
    assert now_stamp().endswith("+00:00")


def test_observability(monkeypatch: pytest.MonkeyPatch) -> None:
    observability.configure_logging("INFO")
    observability.configure_logging("INFO")
    logger = observability.get_logger("test")
    assert logger is not None
    monkeypatch.setenv("SENTRY_DSN", "")
    assert observability.init_error_tracking() is False
    assert observability.init_error_tracking("  ") is False
    observability.record_command("healthcheck", "ok")
    observability.record_command("", "error")
    observability.record_mutation("production")
    text = observability.metrics_text()
    assert "promptbook_commands_total" in text
    assert "promptbook_mutations_total" in text


def test_observability_bad_level(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(observability, "_configured", False)
    with pytest.raises(ValueError, match="unknown log level"):
        observability.configure_logging("LOUD")
    monkeypatch.setattr(observability, "_configured", True)


def test_error_helpers() -> None:
    assert validation("x_invalid", "bad").code == "x_invalid"
    assert conflict("x_exists", "dup").code == "x_exists"
    missing = not_found("venue", 9)
    assert missing.code == "venue_not_found"
    assert "9" in missing.message


def test_stale_days_validation() -> None:
    assert require_stale_days(30, 1, 365) == 30
    with raises_code("stale_days_invalid"):
        require_stale_days(0, 1, 365)
    with raises_code("stale_days_invalid"):
        require_stale_days(True, 1, 365)  # type: ignore[arg-type]


def test_store_migrations_and_health(tmp_path: Path) -> None:
    path = tmp_path / "nested" / "promptbook.db"
    conn = init_db(str(path))
    try:
        assert schema_version(conn) >= 5
        assert apply_migrations(conn) == schema_version(conn)
        assert integrity_ok(conn) is True
        require_database(conn)
        report = health_report(conn)
        assert report["status"] == "ok"
        assert report["records"]["productions"] == 0
    finally:
        conn.close()
    if os.name == "posix":
        assert stat.S_IMODE(path.stat().st_mode) == 0o600


def test_store_uninitialised_and_too_new() -> None:
    conn = connect(":memory:")
    try:
        assert schema_version(conn) == 0
        with raises_code("database_not_initialised"):
            require_database(conn)
        report = health_report(conn)
        assert report["status"] == "unhealthy"
        assert report["records"] == {}
        conn.execute(
            "CREATE TABLE schema_migrations (version INTEGER PRIMARY KEY,"
            " name TEXT NOT NULL, applied_at TEXT NOT NULL)"
        )
        conn.execute(
            "INSERT INTO schema_migrations VALUES (999, 'future', 'now')"
        )
        with raises_code("database_too_new"):
            apply_migrations(conn)
    finally:
        conn.close()


def test_mutation_atomicity(db: sqlite3.Connection) -> None:
    with raises_code("actor_required"):
        with mutation(db, "  "):
            pass
    with pytest.raises(RuntimeError, match="boom"):
        with mutation(db, "sam"):
            db.execute(
                "INSERT INTO productions (code, title, created_at,"
                " updated_at) VALUES ('X-1', 'X', 'now', 'now')"
            )
            raise RuntimeError("boom")
    count = db.execute("SELECT COUNT(*) FROM productions").fetchone()[0]
    assert count == 0
    with mutation(db, "sam"):
        with mutation(db, "sam"):
            db.execute(
                "INSERT INTO productions (code, title, created_at,"
                " updated_at) VALUES ('X-2', 'Y', 'now', 'now')"
            )
    count = db.execute("SELECT COUNT(*) FROM productions").fetchone()[0]
    assert count == 1
    with pytest.raises(RuntimeError, match="inner"):
        with mutation(db, "sam"):
            db.execute(
                "INSERT INTO productions (code, title, created_at,"
                " updated_at) VALUES ('X-3', 'Z', 'now', 'now')"
            )
            with mutation(db, "sam"):
                raise RuntimeError("inner")
    count = db.execute("SELECT COUNT(*) FROM productions").fetchone()[0]
    assert count == 1
