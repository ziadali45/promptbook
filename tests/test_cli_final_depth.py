"""Final depth CLI leaves through the real parser."""

from __future__ import annotations

from tests.conftest import CliRunner


def test_final_depth_cli_round_trip(cli: CliRunner) -> None:
    production = cli.ok(
        "productions",
        "add",
        "--code",
        "PROD-FINAL",
        "--title",
        "Final Show",
        "--opens-on",
        "2027-03-01",
        "--closes-on",
        "2027-03-20",
    )
    production_id = str(production["id"])
    royalty = cli.ok(
        "productions",
        "royalty-draft",
        "--id",
        production_id,
        "--period-label",
        "2027-03",
        "--gross-cents",
        "1000000",
        "--rate-bp",
        "800",
    )
    assert royalty["royalty_cents"] == 80000
    assert royalty["status"] == "draft"
    summary = cli.ok(
        "productions", "royalty-summary", "--id", production_id
    )
    assert summary["statements"] == 1
    assert summary["owed_cents"] == 0
    liability = cli.ok("productions", "refund-liability")
    assert liability["requests"] == 0
    assert liability["promised_cents"] == 0
    cash = cli.ok(
        "productions",
        "cash-count",
        "--counted-on",
        "2027-03-08",
        "--counted-by",
        "priya",
        "--expected-cents",
        "50000",
        "--counted-cents",
        "50000",
    )
    assert cash["status"] == "counted"
    cash_summary = cli.ok("productions", "cash-summary")
    assert cash_summary["counts"] == 1
    assert cash_summary["variance_cents"] == 0
    failed = cli.fails(
        1,
        "productions",
        "royalty-draft",
        "--id",
        production_id,
        "--period-label",
        "2027-03",
    )
    assert failed["error"] == "royalty_period_exists"
