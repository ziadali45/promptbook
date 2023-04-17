"""CLI round trips for venues and bookings."""

from __future__ import annotations

import pytest

from conftest import CliRunner


def test_cli_venue_round_trip(cli: CliRunner, capsys: pytest.CaptureFixture[str]) -> None:
    cli.ok("init", capsys=capsys)
    venue = cli.ok(
        "venues",
        "add",
        "--code",
        "VEN-GRAND",
        "--name",
        "Grand",
        "--city",
        "Northbridge",
        "--capacity",
        "450",
        "--stage-width-cm",
        "1200",
        "--hire-cost-cents",
        "1800.00",
        capsys=capsys,
    )
    assert venue["hire_cost_cents"] == 180000
    assert cli.ok("venues", "list", capsys=capsys)["total"] == 1
    fitting = cli.ok("venues", "fitting", "--min-capacity", "400", capsys=capsys)
    assert fitting["items"][0]["code"] == "VEN-GRAND"
    booking = cli.ok(
        "bookings",
        "book",
        "--id",
        str(venue["id"]),
        "--booking-on",
        "2027-03-01",
        "--starts-at",
        "18:00",
        "--ends-at",
        "22:00",
        capsys=capsys,
    )
    assert booking["status"] == "confirmed"
    error = cli.fails(
        1,
        "bookings",
        "book",
        "--id",
        str(venue["id"]),
        "--booking-on",
        "2027-03-01",
        "--starts-at",
        "21:00",
        "--ends-at",
        "23:00",
        capsys=capsys,
    )
    assert error["error"] == "venue_booking_overlap"
    cli.ok(
        "bookings",
        "blackout",
        "--id",
        str(venue["id"]),
        "--starts-on",
        "2027-04-01",
        "--ends-on",
        "2027-04-10",
        "--reason",
        "refurbishment",
        capsys=capsys,
    )
    assert cli.ok("bookings", "blackouts", "--id", str(venue["id"]), capsys=capsys)["total"] == 1
    between = cli.ok(
        "bookings",
        "between",
        "--since",
        "2027-03-01",
        "--until",
        "2027-03-31",
        capsys=capsys,
    )
    assert between["total"] == 1
