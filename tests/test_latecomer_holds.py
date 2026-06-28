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
