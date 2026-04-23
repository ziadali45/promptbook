"""Box office floats: drawer counts and variance."""

from __future__ import annotations

import sqlite3

from tests.conftest import act, make_performance, refuses

from promptbook.box_floats import count_box_float, float_variance


def test_count_and_variance(db: sqlite3.Connection) -> None:
    float_production, float_performance = make_performance(db)
    counted = act(
        count_box_float,
        db,
        float_performance,
        opening_float_cents="50.00",
        cash_takings_cents=12000,
        counted_cents="168.50",
        counted_on="2027-03-01",
    )
    assert counted.opening_float_cents == 5000
    assert counted.counted_by == "sam"
    summary = float_variance(db, float_production)
    assert summary["counts"] == 1
    assert summary["short_counts"] == 1
    assert summary["net_variance_cents"] == -150
    assert summary["worst_shortfall_cents"] == -150
    refuses(
        "box_float_exists",
        count_box_float,
        db,
        float_performance,
        opening_float_cents=0,
        cash_takings_cents=0,
        counted_cents=0,
        counted_on="2027-03-01",
    )
