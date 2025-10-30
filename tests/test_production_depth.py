"""Budgets, milestones, readiness, risks, decisions."""

from __future__ import annotations

import sqlite3

from conftest import act, raises_code
from promptbook.budgets import budget_totals, budget_variance, create_line, set_line_status
from promptbook.planning import (
    create_milestone,
    create_readiness,
    readiness_report,
    set_milestone_status,
    set_readiness_status,
)
from promptbook.productions import Production
from promptbook.risks import create_decision, create_risk, list_decisions, top_risks


def test_budget_variance(db: sqlite3.Connection, production: Production) -> None:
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


def test_milestones_readiness_risks(db: sqlite3.Connection, production: Production) -> None:
    milestone = act(create_milestone, db, production.id, name="First dress", due_on="2027-02-20")
    with raises_code("completed_on_required"):
        act(set_milestone_status, db, milestone.id, status="reached")
    reached = act(
        set_milestone_status, db, milestone.id, status="reached", completed_on="2027-02-19"
    )
    assert reached.completed_on == "2027-02-19"
    item = act(create_readiness, db, production.id, area="set", item="Trap door tested")
    act(create_readiness, db, production.id, area="set", item="Backdrop hung")
    with raises_code("checked_by_required"):
        act(set_readiness_status, db, item.id, status="ready", checked_on="2027-02-19")
    act(
        set_readiness_status, db, item.id, status="ready", checked_by="Sam", checked_on="2027-02-19"
    )
    report = readiness_report(db, production.id)
    assert report[0]["ready_percent"] == 50.0
    risk = act(create_risk, db, production.id, title="Lead illness", likelihood=4, impact=5)
    assert risk.score == 20
    assert top_risks(db, production.id)[0]["score"] == 20
    act(
        create_decision,
        db,
        production.id,
        decided_on="2027-01-15",
        decision="Open a week later",
        decided_by="Sam",
        rationale="Set build slipped",
    )
    assert list_decisions(db, production.id).total == 1
