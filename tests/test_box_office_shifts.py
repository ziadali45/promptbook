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
        evening.id,
        closed_at="22:15",
        counted_cents=49800,
    )
    assert closed.status == "closed"
    refuses(
        "shift_not_open",
        close_box_office_shift,
        db,
        evening.id,
        closed_at="22:20",
        counted_cents=49800,
    )
    matinee = act(
        open_box_office_shift,
        db,
        shift_performance,
        cashier="tom",
        opened_at="13:30",
        expected_cents=20000,
    )
    disputed = act(
        close_box_office_shift,
        db,
        matinee.id,
        closed_at="17:00",
        counted_cents=18000,
    )
    assert disputed.status == "disputed"
    summary = shift_summary(db, shift_performance)
    assert summary["shifts"] == 2
    assert summary["disputed"] == 1
    assert summary["variance_cents"] == -2200
    assert summary["balanced_bp"] == 5000
