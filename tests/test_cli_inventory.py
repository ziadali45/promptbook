"""CLI round trips for props, costumes, and fittings."""

from __future__ import annotations

from conftest import CliRunner


def test_cli_inventory_round_trip(cli: CliRunner) -> None:
    cli.ok("init")
    production = cli.ok(
        "productions",
        "add",
        "--code",
        "PROD-HAMLET",
        "--title",
        "Hamlet",
    )
    person = cli.ok(
        "people",
        "add",
        "--code",
        "PER-ADA",
        "--name",
        "Ada",
    )
    prop = cli.ok(
        "props",
        "add",
        "--code",
        "PROP-SKULL",
        "--name",
        "Skull",
        "--quantity",
        "2",
        "--replacement-cost-cents",
        "45.00",
    )
    assignment = cli.ok(
        "props",
        "assign",
        "--id",
        str(prop["id"]),
        "--production-id",
        str(production["id"]),
        "--quantity",
        "2",
        "--scene",
        "5.1",
    )
    cli.ok(
        "props",
        "assignment-status",
        "--id",
        str(assignment["id"]),
        "--status",
        "checked_out",
    )
    readiness = cli.ok("props", "readiness", "--id", str(production["id"]))
    assert readiness["items"][0]["status"] == "checked_out"
    costume = cli.ok(
        "costumes",
        "add",
        "--code",
        "COS-CLOAK",
        "--name",
        "Cloak",
        "--cleaning-state",
        "needs_cleaning",
    )
    queue = cli.ok("costumes", "cleaning-queue")
    assert queue["items"][0]["code"] == "COS-CLOAK"
    fitting = cli.ok(
        "fittings",
        "schedule",
        "--id",
        str(costume["id"]),
        "--person-id",
        str(person["id"]),
        "--production-id",
        str(production["id"]),
        "--fitting-on",
        "2027-02-10",
    )
    cli.ok(
        "fittings",
        "status",
        "--id",
        str(fitting["id"]),
        "--status",
        "fitted",
    )
    plot = cli.ok("fittings", "plot", "--id", str(production["id"]))
    assert plot["items"][0]["status"] == "fitted"
