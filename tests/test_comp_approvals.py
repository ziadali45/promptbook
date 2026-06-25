"""Comp approvals: cap, self-approval guard, summary."""

from __future__ import annotations

import sqlite3

from tests.conftest import act, make_performance, refuses

from promptbook.comp_approvals import (
    comp_summary,
    decide_comp_tickets,
    request_comp_tickets,
)


def test_comp_summary(db: sqlite3.Connection) -> None:
    _, comp_performance = make_performance(db, capacity=100)
    press = act(
        request_comp_tickets,
        db,
        comp_performance,
        seats=6,
        reason="press",
    )
    refuses(
        "comp_cap",
        request_comp_tickets,
        db,
        comp_performance,
        seats=5,
        reason="sponsor",
    )
    refuses(
        "comp_reason",
        request_comp_tickets,
        db,
        comp_performance,
        seats=1,
        reason="friends",
    )
    refuses("comp_self", decide_comp_tickets, db, press.id)
    decided = act(
        decide_comp_tickets,
        db,
        press.id,
        actor="producer",
    )
    assert decided.status == "approved"
    assert decided.approved_by == "producer"
    refuses(
        "comp_decided",
        decide_comp_tickets,
        db,
        press.id,
        actor="producer",
    )
    summary = comp_summary(db, comp_performance)
    assert summary["approved_seats"] == 6
    assert summary["cap_seats"] == 10
    assert summary["cap_used_bp"] == 6000
