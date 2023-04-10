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
