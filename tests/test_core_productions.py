"""Core production depth: lifecycle windows and gates."""

from __future__ import annotations

import sqlite3

from conftest import make_production
from promptbook.productions import run_window


def test_run_window_counts_inclusive_run_days(db: sqlite3.Connection) -> None:
    show = make_production(db)
    window = run_window(db, show.id, as_of="2027-02-15")
    assert window["days_to_opening"] == 14
    assert window["run_days"] == 20
    assert window["has_opened"] is False
    later = run_window(db, show.id, as_of="2027-03-21")
    assert later["has_opened"] is True
    assert later["has_closed"] is True
    assert later["days_to_opening"] == -20
