"""Budgets, milestones, readiness, risks, decisions."""

from __future__ import annotations

import sqlite3

from conftest import act, make_production, raises_code
from promptbook.budgets import budget_totals, budget_variance, create_line, set_line_status
from promptbook.planning import (
    create_milestone,
    create_readiness,
    readiness_report,
    set_milestone_status,
    set_readiness_status,
)
from promptbook.risks import create_decision, create_risk, list_decisions, top_risks


def test_budget_variance(db: sqlite3.Connection) -> None:
    production = make_production(db)
    line = act(
        create_line,
        db,
        production.id,
        category="set",
        planned_cents="1000.00",
        committed_cents=80000,
        actual_cents=65000,
    )
    act(create_line, db, production.id, category="set", planned_cents=20000, actual_cents=25000)
    rows = budget_variance(db, production.id)
    assert rows[0]["planned_cents"] == 120000
    assert rows[0]["variance_cents"] == 30000
    assert rows[0]["owing_cents"] == -10000
    assert budget_totals(db, production.id)["actual_cents"] == 90000
    with raises_code("approved_by_required"):
        act(set_line_status, db, line.id, status="approved")
    approved = act(set_line_status, db, line.id, status="approved", approved_by="Sam")
    assert approved.approved_by == "Sam"
