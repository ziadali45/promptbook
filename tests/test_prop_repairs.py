"""Prop repairs: report, close, summary."""

from __future__ import annotations

import sqlite3

from tests.conftest import ACTOR, NOW, act, refuses

from promptbook.prop_repairs import (
    close_prop_repair,
    prop_repair_summary,
    report_prop_repair,
)
from promptbook.props import create_prop


def test_prop_repair_lifecycle(db: sqlite3.Connection) -> None:
    prop = create_prop(
        db,
        actor=ACTOR,
        now=NOW,
        code="PROP-SKULL",
        name="Skull",
        category="hand_prop",
        quantity=1,
    )
    repair = act(
        report_prop_repair,
        db,
        prop.id,
        reported_on="2027-03-02",
        fault="jaw hinge loose",
        repairer="props workshop",
    )
    refuses(
        "prop_repair_open",
        report_prop_repair,
        db,
        prop.id,
        reported_on="2027-03-03",
        fault="crack",
    )
    closed = act(
        close_prop_repair,
        db,
        repair.id,
        repaired_on="2027-03-06",
        cost_cents="12.00",
    )
    assert closed.status == "repaired"
    summary = prop_repair_summary(db)
    assert summary["cost_cents"] == 1200
    assert summary["average_days_out"] == 4
    assert summary["open_repairs"] == 0
