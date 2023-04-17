"""CLI round trips for roles and castings."""

from __future__ import annotations

import pytest

from conftest import CliRunner


def test_cli_casting_round_trip(cli: CliRunner, capsys: pytest.CaptureFixture[str]) -> None:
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
    role = cli.ok(
        "roles",
        "add",
        "--id",
        str(production["id"]),
        "--code",
        "ROLE-HAMLET",
        "--name",
        "Hamlet",
        "--kind",
        "principal",
        "--billing-order",
        "1",
        capsys=capsys,
    )
    assert cli.ok("roles", "list", "--id", str(production["id"]), capsys=capsys)["total"] == 1
    person = cli.ok(
        "people",
        "add",
        "--code",
        "PER-ADA",
        "--name",
        "Ada",
        capsys=capsys,
    )
    casting = cli.ok(
        "castings",
        "offer",
        "--role-id",
        str(role["id"]),
        "--person-id",
        str(person["id"]),
        "--fee-cents",
        "2500.00",
        capsys=capsys,
    )
    assert casting["fee_cents"] == 250000
    cli.ok(
        "castings",
        "status",
        "--id",
        str(casting["id"]),
        "--status",
        "accepted",
        capsys=capsys,
    )
    board = cli.ok("castings", "board", "--id", str(production["id"]), capsys=capsys)
    assert board["items"][0]["person_name"] == "Ada"
    assert cli.ok("castings", "uncast", "--id", str(production["id"]), capsys=capsys)["total"] == 0
    health = cli.ok("healthcheck", capsys=capsys)
    assert health["status"] == "ok"
    assert cli.ok("health", capsys=capsys)["status"] == "ok"
    assert cli.ok("version", capsys=capsys)["version"]
