"""CLI round trips for roles and castings."""

from __future__ import annotations

from conftest import CliRunner


def test_cli_casting_round_trip(cli: CliRunner) -> None:
    cli.ok("init")
    production = cli.ok(
        "productions",
        "add",
        "--code",
        "PROD-HAMLET",
        "--title",
        "Hamlet",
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
    )
    assert cli.ok("roles", "list", "--id", str(production["id"]))["total"] == 1
    person = cli.ok(
        "people",
        "add",
        "--code",
        "PER-ADA",
        "--name",
        "Ada",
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
    )
    assert casting["fee_cents"] == 250000
    cli.ok(
        "castings",
        "status",
        "--id",
        str(casting["id"]),
        "--status",
        "accepted",
    )
    board = cli.ok("castings", "board", "--id", str(production["id"]))
    assert board["items"][0]["person_name"] == "Ada"
    assert cli.ok("castings", "uncast", "--id", str(production["id"]))["total"] == 0
    health = cli.ok("healthcheck")
    assert health["status"] == "ok"
    assert cli.ok("health")["status"] == "ok"
    assert cli.ok("version")["version"]
