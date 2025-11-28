"""Cashflow forecast and production P&L."""

from __future__ import annotations

import sqlite3

from conftest import CliRunner, act
from promptbook.finance_reports import cashflow_forecast, production_pnl
from promptbook.invoices import (
    create_bill,
    create_invoice,
    set_bill_status,
    set_invoice_status,
)
from promptbook.productions import Production


def test_cashflow_buckets(db: sqlite3.Connection) -> None:
    invoice = act(
        create_invoice,
        db,
        code="INV-1",
        customer="School",
        issued_on="2027-03-01",
        due_on="2027-03-10",
        amount_cents="1000.00",
    )
    act(set_invoice_status, db, invoice.id, status="sent")
    bill = act(
        create_bill,
        db,
        supplier="Yard",
        received_on="2027-03-01",
        due_on="2027-03-20",
        amount_cents="400.00",
    )
    act(set_bill_status, db, bill.id, status="approved")
    weeks = cashflow_forecast(db, as_of="2027-03-08", weeks=3)
    assert weeks[0]["inflow_cents"] == 100000
    assert weeks[0]["outflow_cents"] == 0
    assert weeks[1]["outflow_cents"] == 40000
    assert weeks[2]["net_cents"] == 0


def test_pnl_empty_production(db: sqlite3.Connection, production: Production) -> None:
    pnl = production_pnl(db, production.id)
    assert pnl["income_cents"] == 0
    assert pnl["net_cents"] == 0


def test_reports_cli(cli: CliRunner) -> None:
    production = cli.ok("productions", "add", "--code", "PROD-HAMLET", "--title", "Hamlet")
    pnl = cli.ok("reports", "pnl", "--id", str(production["id"]))
    assert pnl["title"] == "Hamlet"
    flow = cli.ok("reports", "cashflow", "--as-of", "2027-03-08", "--weeks", "2")
    assert flow["total"] == 2


def test_production_margin_ranking(db: sqlite3.Connection, production: Production) -> None:
    from promptbook.budgets import create_line
    from promptbook.finance_reports import production_margin_ranking

    act(
        create_line, db, production.id, category="set", planned_cents="100.00", actual_cents="80.00"
    )
    ranking = production_margin_ranking(db)
    assert ranking[0]["code"] == "PROD-HAMLET"
    assert ranking[0]["actual_cents"] == 8000
    assert ranking[0]["margin_cents"] == -8000
    assert ranking[0]["rank"] == 1
