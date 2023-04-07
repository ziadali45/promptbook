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
