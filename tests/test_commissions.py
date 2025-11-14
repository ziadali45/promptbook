"""Commissions and instalments."""

from __future__ import annotations

import sqlite3

from conftest import CliRunner, act, raises_code
from promptbook.commissions import (
    Commission,
    commission_pipeline,
    create_commission,
    delivery_risk,
    instalments_due,
    list_commissions,
    list_instalments,
    pay_instalment,
    schedule_instalment,
    set_commission_status,
    set_instalment_status,
)
from promptbook.productions import Production


def _brief(conn: sqlite3.Connection, **overrides: object) -> Commission:
    values: dict[str, object] = {
        "code": "COM-NEWPLAY",
        "title": "The Glass Orchard",
        "writer": "Mina Hart",
        "fee_cents": 120000,
        "commissioned_on": "2027-01-10",
        "delivery_due_on": "2027-06-01",
    }
    values.update(overrides)
    return act(create_commission, conn, **values)


def test_brief_window_and_production_link(db: sqlite3.Connection, production: Production) -> None:
    orchard = _brief(db, production_id=production.id)
    assert orchard.status == "briefed"
    assert orchard.unpaid_cents == 120000
    with raises_code("commission_window_invalid"):
        _brief(db, code="COM-LATE", delivery_due_on="2027-01-01")
    with raises_code("production_not_found"):
        _brief(db, code="COM-ORPHAN", production_id=999)
    assert [row.code for row in list_commissions(db).items] == ["COM-NEWPLAY"]


def test_instalments_cannot_overschedule_fee(db: sqlite3.Connection) -> None:
    orchard = _brief(db)
    signing = act(
        schedule_instalment,
        db,
        orchard.id,
        label="Signing",
        amount_cents=40000,
        due_on="2027-01-15",
    )
    assert signing.status == "scheduled"
    with raises_code("commission_overscheduled"):
        act(schedule_instalment, db, orchard.id, label="Delivery", amount_cents=90000)
    act(
        schedule_instalment,
        db,
        orchard.id,
        label="Delivery",
        amount_cents=80000,
        due_on="2027-06-01",
    )
    stages = list_instalments(db, orchard.id).items
    assert [stage.label for stage in stages] == ["Signing", "Delivery"]


def test_paying_instalment_moves_fee_balance(db: sqlite3.Connection) -> None:
    orchard = _brief(db)
    signing = act(schedule_instalment, db, orchard.id, label="Signing", amount_cents=40000)
    with raises_code("instalment_pay_via_pay"):
        act(set_instalment_status, db, signing.id, status="paid")
    paid_stage = act(pay_instalment, db, signing.id, paid_on="2027-01-16")
    assert paid_stage.paid_on == "2027-01-16"
    refreshed = list_commissions(db).items[0]
    assert (refreshed.paid_cents, refreshed.unpaid_cents) == (40000, 80000)
    with raises_code("instalment_not_payable"):
        act(pay_instalment, db, signing.id, paid_on="2027-01-17")


def test_abandoned_commission_schedules_nothing(db: sqlite3.Connection) -> None:
    orchard = _brief(db)
    act(set_commission_status, db, orchard.id, status="drafting")
    act(set_commission_status, db, orchard.id, status="abandoned")
    with raises_code("commission_abandoned"):
        act(schedule_instalment, db, orchard.id, label="Signing", amount_cents=1000)
    revived = act(set_commission_status, db, orchard.id, status="briefed")
    assert revived.status == "briefed"
    with raises_code("commission_transition_invalid"):
        act(set_commission_status, db, orchard.id, status="produced")


def test_commission_reports(db: sqlite3.Connection) -> None:
    orchard = _brief(db, delivery_due_on="2027-02-01")
    act(
        schedule_instalment,
        db,
        orchard.id,
        label="Signing",
        amount_cents=40000,
        due_on="2027-01-15",
    )
    act(set_commission_status, db, orchard.id, status="drafting")
    pipeline = commission_pipeline(db)
    assert pipeline == [
        {
            "status": "drafting",
            "commissions": 1,
            "fee_cents": 120000,
            "paid_cents": 0,
            "unpaid_cents": 120000,
        }
    ]
    due_rows = instalments_due(db, as_of="2027-01-20")
    assert due_rows[0]["days_overdue"] == 5
    assert due_rows[0]["writer"] == "Mina Hart"
    risk_rows = delivery_risk(db, as_of="2027-01-20")
    assert risk_rows[0]["days_left"] == 12
    assert instalments_due(db, as_of="2027-01-14") == []


def test_commission_cli_round_trip(cli: CliRunner) -> None:
    briefed = cli.ok(
        "commissions",
        "add",
        "--code",
        "COM-CLI",
        "--title",
        "Cli Play",
        "--writer",
        "Jo Writer",
        "--fee-cents",
        "500.00",
    )
    assert briefed["fee_cents"] == 50000
    stage = cli.ok(
        "commission-instalments",
        "add",
        "--id",
        str(briefed["id"]),
        "--label",
        "Signing",
        "--amount-cents",
        "200.00",
        "--due-on",
        "2027-02-01",
    )
    paid = cli.ok(
        "commission-instalments", "pay", "--id", str(stage["id"]), "--paid-on", "2027-02-02"
    )
    assert paid["status"] == "paid"
    pipeline = cli.ok("commissions", "pipeline")
    assert pipeline["items"][0]["unpaid_cents"] == 30000
    refused = cli.fails(
        1,
        "commission-instalments",
        "add",
        "--id",
        str(briefed["id"]),
        "--label",
        "Too much",
        "--amount-cents",
        "400.00",
    )
    assert refused["error"] == "commission_overscheduled"
