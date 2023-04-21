"""CLI round trips for performances and ticketing."""

from __future__ import annotations

from conftest import CliRunner


def test_cli_ticketing_round_trip(cli: CliRunner) -> None:
    cli.ok("init")
    production = cli.ok(
        "productions",
        "add",
        "--code",
        "PROD-HAMLET",
        "--title",
        "Hamlet",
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
    )
    assert performance["capacity"] == 10
    cli.ok(
        "performances",
        "status",
        "--id",
        str(performance["id"]),
        "--status",
        "on_sale",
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
    )
    assert sale["total_cents"] == 10000
    by_type = cli.ok(
        "tickets",
        "by-type",
        "--id",
        str(performance["id"]),
    )
    assert by_type["items"][0]["remaining"] == 6
    box_office = cli.ok(
        "tickets",
        "box-office",
        "--id",
        str(performance["id"]),
    )
    assert box_office["items"][0]["total_cents"] == 10000
