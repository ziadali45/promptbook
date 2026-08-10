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
