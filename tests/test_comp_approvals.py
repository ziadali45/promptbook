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
