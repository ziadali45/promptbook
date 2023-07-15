"""CLI round-trips for production depth families."""

from __future__ import annotations

from conftest import CliRunner


def test_budget_and_readiness_cli(cli: CliRunner) -> None:
    production = cli.ok("productions", "add", "--code", "PROD-HAMLET", "--title", "Hamlet")
    pid = str(production["id"])
    line = cli.ok(
        "budgets",
        "add",
        "--id",
        pid,
        "--category",
        "set",
        "--planned-cents",
        "1000.00",
        "--actual-cents",
        "650.00",
    )
    assert line["planned_cents"] == 100000
    variance = cli.ok("budgets", "variance", "--id", pid)
    assert variance["items"][0]["variance_cents"] == 35000
    item = cli.ok(
        "readiness",
        "add",
        "--id",
        pid,
        "--area",
        "set",
        "--item",
        "Trap door tested",
    )
    signed = cli.ok(
        "readiness",
        "status",
        "--id",
        str(item["id"]),
        "--status",
        "ready",
        "--checked-by",
        "Sam",
        "--checked-on",
        "2027-02-19",
    )
    assert signed["checked_by"] == "Sam"
    report = cli.ok("readiness", "report", "--id", pid)
    assert report["items"][0]["ready_percent"] == 100.0
