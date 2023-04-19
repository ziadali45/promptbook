"""CLI round trips for performances and ticketing."""

from __future__ import annotations

import pytest

from conftest import CliRunner


def test_cli_ticketing_round_trip(cli: CliRunner, capsys: pytest.CaptureFixture[str]) -> None:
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
    venue = cli.ok(
        "venues",
        "add",
        "--code",
        "VEN-GRAND",
        "--name",
        "Grand",
        "--capacity",
        "10",
        capsys=capsys,
    )
    performance = cli.ok(
        "performances",
        "schedule",
        "--id",
        str(production["id"]),
        "--venue-id",
        str(venue["id"]),
        "--performance-on",
        "2027-03-01",
        "--starts-at",
        "19:30",
        capsys=capsys,
    )
    assert performance["capacity"] == 10
    cli.ok(
        "performances",
        "status",
        "--id",
        str(performance["id"]),
        "--status",
        "on_sale",
        capsys=capsys,
    )
    ticket_type = cli.ok(
        "tickets",
        "add-type",
        "--id",
        str(performance["id"]),
        "--code",
        "STD",
        "--name",
        "Standard",
        "--price-cents",
        "25.00",
        capsys=capsys,
    )
    sale = cli.ok(
        "tickets",
        "sell",
        "--id",
        str(performance["id"]),
        "--ticket-type-id",
        str(ticket_type["id"]),
        "--sold-on",
        "2027-02-01",
        "--quantity",
        "4",
        capsys=capsys,
    )
    assert sale["total_cents"] == 10000
    by_type = cli.ok(
        "tickets",
        "by-type",
        "--id",
        str(performance["id"]),
        capsys=capsys,
    )
    assert by_type["items"][0]["remaining"] == 6
    box_office = cli.ok(
        "tickets",
        "box-office",
        "--id",
        str(performance["id"]),
        capsys=capsys,
    )
    assert box_office["items"][0]["total_cents"] == 10000
