"""Latecomer holds: holding, seating, losing seats."""

from __future__ import annotations

import sqlite3

from tests.conftest import act, make_performance, refuses

from promptbook.latecomer_holds import (
    hold_latecomer_seats,
    latecomer_hold_summary,
    settle_latecomer_hold,
)


def test_latecomer_hold_summary(db: sqlite3.Connection) -> None:
    _, hold_performance = make_performance(db, capacity=50)
    smiths = act(
        hold_latecomer_seats,
        db,
        hold_performance,
        party_name="Smith party",
        held_until="19:45",
        seats=4,
    )
    jones = act(
        hold_latecomer_seats,
        db,
        hold_performance,
        party_name="Jones party",
        held_until="19:50",
        seats=2,
    )
    refuses(
        "hold_seats",
        hold_latecomer_seats,
        db,
        hold_performance,
        party_name="Huge party",
        held_until="20:00",
        seats=51,
    )
    refuses("hold_outcome", settle_latecomer_hold, db, smiths.id, outcome="lost")
    act(settle_latecomer_hold, db, smiths.id, outcome="seated")
    act(settle_latecomer_hold, db, jones.id, outcome="no_show")
    refuses("hold_settled", settle_latecomer_hold, db, smiths.id)
    summary = latecomer_hold_summary(db, hold_performance)
    assert summary["holds"] == 2
    assert summary["seats_seated"] == 4
    assert summary["seats_lost"] == 2
    assert summary["seated_bp"] == 6666
