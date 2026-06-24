"""Understudy swaps: cover confirmation and summary."""

from __future__ import annotations

import sqlite3

from tests.conftest import act, make_performance, make_person, make_role, refuses

from promptbook.understudy_swaps import (
    confirm_understudy_swap,
    stand_down_swap,
    swap_summary,
)


def test_swap_summary(db: sqlite3.Connection) -> None:
    swap_production, swap_performance = make_performance(db)
    role = make_role(db, swap_production)
    cover = make_person(db, code="PER-COVER", name="Cover Actor")
    swap = act(
        confirm_understudy_swap,
        db,
        swap_performance,
        role.id,
        cover.id,
        reason="illness",
        announced=True,
    )
    refuses(
        "swap_role_covered",
        confirm_understudy_swap,
        db,
        swap_performance,
        role.id,
        cover.id,
        reason="leave",
    )
    refuses(
        "swap_reason",
        confirm_understudy_swap,
        db,
        swap_performance,
        role.id,
        cover.id,
        reason="holiday",
    )
    summary = swap_summary(db, swap_performance)
    assert summary["confirmed_covers"] == 1
    assert summary["by_reason"]["illness"] == 1
    assert summary["announced_share_bp"] == 10000
    act(stand_down_swap, db, swap.id)
    after = swap_summary(db, swap_performance)
    assert after["confirmed_covers"] == 0
    assert after["stood_down"] == 1
    refuses("swap_not_confirmed", stand_down_swap, db, swap.id)
