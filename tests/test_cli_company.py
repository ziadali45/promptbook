"""CLI round trips for auditions, payroll, and vouchers."""

from __future__ import annotations

from conftest import CliRunner


def test_audition_cli_round_trip(cli: CliRunner) -> None:
    show = cli.ok(
        "productions",
        "add",
        "--code",
        "PROD-CLI",
        "--title",
        "Cli Show",
        "--opens-on",
        "2027-05-01",
        "--closes-on",
        "2027-05-20",
    )
    session = cli.ok(
        "audition-sessions",
        "add",
        "--id",
        str(show["id"]),
        "--session-on",
        "2027-04-01",
        "--starts-at",
        "10:00",
        "--ends-at",
        "12:00",
        "--capacity",
        "5",
    )
    assert session["status"] == "scheduled"
    hopeful = cli.ok(
        "auditionees",
        "add",
        "--id",
        str(session["id"]),
        "--name",
        "Sue",
        "--slot-at",
        "10:30",
    )
    cli.ok("auditionees", "status", "--id", str(hopeful["id"]), "--status", "seen")
    scored = cli.ok("auditionees", "score", "--id", str(hopeful["id"]), "--score", "77")
    assert scored["score"] == 77
    board = cli.ok("audition-sessions", "board", "--id", str(show["id"]))
    assert board["items"][0]["name"] == "Sue"

