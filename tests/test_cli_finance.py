"""CLI round-trip for finance families."""

from __future__ import annotations

from conftest import CliRunner


def test_finance_cli(cli: CliRunner) -> None:
    cash = cli.ok(
        "accounts",
        "add",
        "--code",
        "1000",
        "--name",
        "Cash",
        "--kind",
        "asset",
    )
    sales = cli.ok(
        "accounts",
        "add",
        "--code",
        "4000",
        "--name",
        "Ticket sales",
        "--kind",
        "income",
    )
    entry = cli.ok(
        "journals",
        "add",
        "--entry-on",
        "2027-03-01",
        "--memo",
        "Box office",
    )
    cli.ok(
        "journal-lines",
        "add",
        "--id",
        str(entry["id"]),
        "--account-id",
        str(cash["id"]),
        "--debit-cents",
        "500.00",
    )
    cli.ok(
        "journal-lines",
        "add",
        "--id",
        str(entry["id"]),
        "--account-id",
        str(sales["id"]),
        "--credit-cents",
        "500.00",
    )
    totals = cli.ok("journals", "totals", "--id", str(entry["id"]))
    assert totals["balanced"] is True
    cli.ok(
        "journals",
        "status",
        "--id",
        str(entry["id"]),
        "--status",
        "posted",
    )
    balance = cli.ok("journals", "trial-balance")
    assert balance["items"][0]["balance_cents"] == 50000


def test_invoice_payment_cli(cli: CliRunner) -> None:
    invoice = cli.ok(
        "invoices",
        "add",
        "--code",
        "INV-1",
        "--customer",
        "School",
        "--issued-on",
        "2027-03-01",
        "--due-on",
        "2027-03-31",
        "--amount-cents",
        "1000.00",
    )
    cli.ok("invoices", "status", "--id", str(invoice["id"]), "--status", "sent")
    payment = cli.ok(
        "payments",
        "record",
        "--paid-on",
        "2027-03-10",
        "--invoice-id",
        str(invoice["id"]),
        "--amount-cents",
        "400.00",
    )
    assert payment["kind"] == "invoice"
    shown = cli.ok("invoices", "show", "--id", str(invoice["id"]))
    assert shown["status"] == "part_paid"
