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
