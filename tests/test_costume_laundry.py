"""Costume laundry: send, return, turnaround."""

from __future__ import annotations

import sqlite3

from tests.conftest import ACTOR, NOW, act, refuses

from promptbook.costume_laundry import (
    laundry_turnaround,
    return_costume_laundry,
    send_costume_laundry,
)
from promptbook.costumes import create_costume


def test_laundry_lifecycle(db: sqlite3.Connection) -> None:
    costume = create_costume(
        db,
        actor=ACTOR,
        now=NOW,
        code="COS-CLOAK",
        name="Black cloak",
        size="M",
        period="Elizabethan",
    )
    run = act(
        send_costume_laundry,
        db,
        costume.id,
        sent_on="2027-03-02",
        cost_cents="18.50",
        cleaner="Stage Clean",
    )
    refuses(
        "costume_already_out",
        send_costume_laundry,
        db,
        costume.id,
        sent_on="2027-03-03",
    )
    returned = act(return_costume_laundry, db, run.id, returned_on="2027-03-05")
    assert returned.status == "returned"
    summary = laundry_turnaround(db)
    assert summary["cost_cents"] == 1850
    assert summary["average_turnaround_days"] == 3
    assert summary["out_now"] == 0
