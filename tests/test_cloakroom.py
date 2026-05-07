"""Cloakroom: check in, claim, unclaimed list."""

from __future__ import annotations

import sqlite3

from tests.conftest import act, make_performance, refuses

from promptbook.cloakroom import (
    check_cloakroom_item,
    claim_cloakroom_item,
    cloakroom_summary,
)


def test_cloakroom_summary(db: sqlite3.Connection) -> None:
    _, cloak_performance = make_performance(db)
    first = act(
        check_cloakroom_item,
        db,
        cloak_performance,
        ticket_number="C-101",
        items="wool coat",
        fee_cents="2.00",
    )
    second = act(
        check_cloakroom_item,
        db,
        cloak_performance,
        ticket_number="C-102",
        items="umbrella",
        fee_cents=200,
    )
    refuses(
        "cloakroom_ticket_taken",
        check_cloakroom_item,
        db,
        cloak_performance,
        ticket_number="C-101",
    )
    act(claim_cloakroom_item, db, first.id, claimed=True)
    act(claim_cloakroom_item, db, second.id, claimed=False)
    summary = cloakroom_summary(db, cloak_performance)
    assert summary["tickets"] == 2
    assert summary["claimed"] == 1
    assert summary["unclaimed"] == 1
    assert summary["fees_cents"] == 400
