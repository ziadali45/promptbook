"""Budget control depth: overspend, transfers, forecasts."""

from __future__ import annotations

import sqlite3

from conftest import act, make_production
from promptbook.budgets import category_share, create_line, overspend_lines
from promptbook.productions import Production


def test_overspend_and_category_share(db: sqlite3.Connection, show: Production) -> None:
    act(
        create_line,
        db,
        show.id,
        category="set",
        planned_cents="100.00",
        actual_cents="130.00",
    )
    act(
        create_line,
        db,
        show.id,
        category="cast",
        planned_cents="300.00",
        actual_cents="200.00",
    )
    over = overspend_lines(db, show.id)
    assert len(over) == 1
    assert over[0]["category"] == "set"
    assert over[0]["overspend_cents"] == 3000
    shares = {row["category"]: row["share_bp"] for row in category_share(db, show.id)}
    assert shares == {"cast": 7500, "set": 2500}


def test_forecast_at_completion(db: sqlite3.Connection, show: Production) -> None:
    from promptbook.budgets import forecast_at_completion

    act(
        create_line,
        db,
        show.id,
        category="venue",
        planned_cents="100.00",
        committed_cents="80.00",
        actual_cents="50.00",
    )
    act(
        create_line,
        db,
        show.id,
        category="rights",
        planned_cents="40.00",
        actual_cents="55.00",
    )
    forecast = forecast_at_completion(db, show.id)
    assert forecast["forecast_cents"] == 13500
    assert forecast["headroom_cents"] == 500
    assert forecast["over_plan"] is False


def test_commit_spend_capped_at_plan(db: sqlite3.Connection, show: Production) -> None:
    from conftest import raises_code
    from promptbook.budgets import commit_spend

    line = act(create_line, db, show.id, category="props", planned_cents="100.00")
    updated = act(commit_spend, db, line.id, amount_cents=6000)
    assert updated.committed_cents == 6000
    with raises_code("commitment_exceeds_plan"):
        act(commit_spend, db, line.id, amount_cents=5000)


def test_record_actual(db: sqlite3.Connection, show: Production) -> None:
    from promptbook.budgets import record_actual

    line = act(create_line, db, show.id, category="travel", planned_cents="50.00")
    updated = act(record_actual, db, line.id, amount_cents=7250)
    assert updated.actual_cents == 7250


def test_approve_all_lines(db: sqlite3.Connection, show: Production) -> None:
    from promptbook.budgets import approve_all_lines, list_lines

    act(create_line, db, show.id, category="set", planned_cents="10.00")
    act(create_line, db, show.id, category="cast", planned_cents="20.00")
    approved = act(approve_all_lines, db, show.id, approved_by="producer")
    assert approved == 2
    assert list_lines(db, show.id, status="approved").total == 2


def test_contingency_status(db: sqlite3.Connection, show: Production) -> None:
    from promptbook.budgets import contingency_status

    act(
        create_line,
        db,
        show.id,
        category="set",
        planned_cents="100.00",
        actual_cents="105.00",
    )
    status = contingency_status(db, show.id)
    assert status["contingency_cents"] == 1000
    assert status["contingency_used_cents"] == 500
    assert status["within_contingency"] is True


def test_draft_lines_awaiting(db: sqlite3.Connection, show: Production) -> None:
    from promptbook.budgets import draft_lines_awaiting

    act(create_line, db, show.id, category="set", planned_cents="10.00")
    act(create_line, db, show.id, category="venue", planned_cents="90.00")
    awaiting = draft_lines_awaiting(db, show.id)
    assert [row["category"] for row in awaiting] == ["venue", "set"]


def test_category_forecast(db: sqlite3.Connection) -> None:
    from promptbook.budgets import category_forecast

    macbeth = make_production(db, code="PROD-MACBETH", title="Macbeth")
    act(
        create_line,
        db,
        macbeth.id,
        category="costume",
        planned_cents="80.00",
        committed_cents="60.00",
        actual_cents="20.00",
    )
    costume_rows = category_forecast(db, macbeth.id)
    assert costume_rows[0]["forecast_cents"] == 6000
    assert costume_rows[0]["headroom_cents"] == 2000


def test_transfer_budget(db: sqlite3.Connection) -> None:
    from promptbook.budget_transfers import list_transfers, transfer_budget
    from promptbook.budgets import get_line

    lear = make_production(db, code="PROD-LEAR", title="King Lear")
    set_line = act(create_line, db, lear.id, category="set", planned_cents="100.00")
    costume_line = act(create_line, db, lear.id, category="costume", planned_cents="50.00")
    moved = act(
        transfer_budget,
        db,
        set_line.id,
        costume_line.id,
        amount_cents=3000,
        transferred_on="2027-02-01",
        reason="Extra fittings",
    )
    assert moved.amount_cents == 3000
    assert get_line(db, set_line.id).planned_cents == 7000
    assert get_line(db, costume_line.id).planned_cents == 8000
    assert list_transfers(db, lear.id).total == 1


def test_transfer_history(db: sqlite3.Connection) -> None:
    from promptbook.budget_transfers import transfer_budget, transfer_history

    lear = make_production(db, code="PROD-LEAR", title="King Lear")
    set_line = act(create_line, db, lear.id, category="set", planned_cents="100.00")
    costume_line = act(create_line, db, lear.id, category="costume", planned_cents="50.00")
    act(
        transfer_budget,
        db,
        set_line.id,
        costume_line.id,
        amount_cents=3000,
        transferred_on="2027-02-01",
    )
    rows = transfer_history(db, lear.id)
    assert rows[0]["from_category"] == "set"
    assert rows[0]["to_category"] == "costume"
    assert rows[0]["amount_cents"] == 3000


def test_burn_rate(db: sqlite3.Connection, show: Production) -> None:
    from promptbook.budgets import burn_rate, record_actual

    line = act(create_line, db, show.id, category="set", planned_cents="100.00")
    act(record_actual, db, line.id, amount_cents=6000)
    report = burn_rate(db, show.id, elapsed_bp=2500)
    assert report["spent_bp"] == 6000
    assert report["ahead_bp"] == 3500
    assert report["burning_fast"] is True


def test_approval_coverage(db: sqlite3.Connection, show: Production) -> None:
    from promptbook.budget_reports import approval_coverage

    act(create_line, db, show.id, category="set", planned_cents="100.00")
    report = approval_coverage(db, show.id)
    assert report["planned_cents"] == 10000
    assert report["approved_bp"] == 0
    assert report["by_status"]["draft"]["lines"] == 1


def test_transfer_guards(db: sqlite3.Connection) -> None:
    from conftest import refuses
    from promptbook.budget_transfers import transfer_budget

    lear = make_production(db, code="PROD-LEAR", title="King Lear")
    other = make_production(db, code="PROD-OTHELLO", title="Othello")
    set_line = act(create_line, db, lear.id, category="set", planned_cents="100.00")
    costume_line = act(create_line, db, lear.id, category="costume", planned_cents="50.00")
    foreign = act(create_line, db, other.id, category="set", planned_cents="10.00")
    day = "2027-02-01"
    refuses(
        "transfer_cross_production",
        transfer_budget,
        db,
        set_line.id,
        foreign.id,
        amount_cents=100,
        transferred_on=day,
    )
    refuses(
        "transfer_same_line",
        transfer_budget,
        db,
        set_line.id,
        set_line.id,
        amount_cents=100,
        transferred_on=day,
    )
    refuses(
        "transfer_amount_required",
        transfer_budget,
        db,
        set_line.id,
        costume_line.id,
        amount_cents=0,
        transferred_on=day,
    )
    refuses(
        "transfer_exceeds_available",
        transfer_budget,
        db,
        set_line.id,
        costume_line.id,
        amount_cents=999999,
        transferred_on=day,
    )


def test_budget_line_guards(db: sqlite3.Connection, show: Production) -> None:
    from conftest import raises_code, refuses
    from promptbook.budgets import (
        approve_all_lines,
        burn_rate,
        commit_spend,
        record_actual,
        set_line_status,
        update_line,
    )

    line = act(create_line, db, show.id, category="set", planned_cents="100.00")
    refuses("approved_by_required", set_line_status, db, line.id, status="approved")
    refuses("commitment_amount_required", commit_spend, db, line.id, amount_cents=0)
    refuses("commitment_exceeds_plan", commit_spend, db, line.id, amount_cents=999999)
    refuses("actual_amount_required", record_actual, db, line.id, amount_cents=0)
    refuses("approved_by_required", approve_all_lines, db, show.id, approved_by="  ")
    with raises_code("elapsed_bp_range"):
        burn_rate(db, show.id, elapsed_bp=10001)
    act(set_line_status, db, line.id, status="approved", approved_by="sam")
    act(set_line_status, db, line.id, status="frozen")
    refuses("budget_line_frozen", update_line, db, line.id, category="props")
    refuses("budget_line_frozen", commit_spend, db, line.id, amount_cents=100)
    refuses("budget_line_frozen", record_actual, db, line.id, amount_cents=100)


def test_category_concentration(db: sqlite3.Connection, show: Production) -> None:
    from promptbook.budget_reports import category_concentration

    act(create_line, db, show.id, category="set", planned_cents="600.00")
    act(create_line, db, show.id, category="cast", planned_cents="300.00")
    act(create_line, db, show.id, category="venue", planned_cents="100.00")
    report = category_concentration(db, show.id)
    assert report["largest_category"] == "set"
    assert report["largest_share_bp"] == 6000
    assert report["top_three_share_bp"] == 10000
    assert report["concentrated"] is True
