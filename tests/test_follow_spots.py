"""Follow spots: operator assignment and coverage."""

from __future__ import annotations

import sqlite3

from tests.conftest import act, make_performance, refuses

from promptbook.follow_spots import assign_follow_spot, follow_spot_summary


def test_follow_spot_summary(db: sqlite3.Connection) -> None:
    _, spot_performance = make_performance(db)
    act(
        assign_follow_spot,
        db,
        spot_performance,
        operator_name="Ruth",
        position="FOH left",
        target_role="Hamlet",
    )
    act(
        assign_follow_spot,
        db,
        spot_performance,
        operator_name="Sam",
        position="FOH right",
        target_role="Ophelia",
    )
    refuses(
        "follow_spot_taken",
        assign_follow_spot,
        db,
        spot_performance,
        operator_name="Jo",
        position="FOH left",
    )
    summary = follow_spot_summary(db, spot_performance)
    assert summary["assigned"] == 2
    assert summary["positions"] == ["FOH left", "FOH right"]
    assert summary["targets"] == ["Hamlet", "Ophelia"]
