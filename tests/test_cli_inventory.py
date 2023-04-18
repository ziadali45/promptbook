"""CLI round trips for props, costumes, and fittings."""

from __future__ import annotations

import pytest

from conftest import CliRunner


def test_cli_inventory_round_trip(cli: CliRunner, capsys: pytest.CaptureFixture[str]) -> None:
    cli.ok("init", capsys=capsys)
    production = cli.ok(
        "productions",
        "add",
        "--code",
        "PROD-HAMLET",
        "--title",
        "Hamlet",
        capsys=capsys,
    )
    person = cli.ok(
        "people",
        "add",
        "--code",
        "PER-ADA",
        "--name",
        "Ada",
        capsys=capsys,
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
        capsys=capsys,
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
        capsys=capsys,
    )
    cli.ok(
        "props",
        "assignment-status",
        "--id",
        str(assignment["id"]),
        "--status",
        "checked_out",
        capsys=capsys,
    )
    readiness = cli.ok("props", "readiness", "--id", str(production["id"]), capsys=capsys)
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
        capsys=capsys,
    )
    queue = cli.ok("costumes", "cleaning-queue", capsys=capsys)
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
        capsys=capsys,
    )
    cli.ok(
        "fittings",
        "status",
        "--id",
        str(fitting["id"]),
        "--status",
        "fitted",
        capsys=capsys,
    )
    plot = cli.ok("fittings", "plot", "--id", str(production["id"]), capsys=capsys)
    assert plot["items"][0]["status"] == "fitted"
