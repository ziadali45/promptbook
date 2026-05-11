"""Box office shifts: opening, variance, disputes."""

from __future__ import annotations

import sqlite3

from tests.conftest import act, make_performance, refuses

from promptbook.box_office_shifts import (
    close_box_office_shift,
    open_box_office_shift,
    shift_summary,
)


def test_shift_summary(db: sqlite3.Connection) -> None:
    _, shift_performance = make_performance(db)
    evening = act(
        open_box_office_shift,
        db,
        shift_performance,
        cashier="priya",
        opened_at="18:30",
        expected_cents=50000,
    )
    refuses(
        "shift_already_open",
        open_box_office_shift,
        db,
        shift_performance,
        cashier="priya",
        opened_at="18:45",
    )
    closed = act(
        close_box_office_shift,
        db,
