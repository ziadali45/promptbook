"""CLI round-trip for rehearsal calls."""

from __future__ import annotations

from conftest import CliRunner


def test_call_round_trip(cli: CliRunner) -> None:
    production = cli.ok("productions", "add", "--code", "PROD-HAMLET", "--title", "Hamlet")
    person = cli.ok("people", "add", "--code", "PER-ADA", "--name", "Ada")
    rehearsal = cli.ok(
        "rehearsals",
        "schedule",
        "--id",
        str(production["id"]),
        "--rehearsal-on",
        "2027-02-01",
        "--starts-at",
        "10:00",
        "--ends-at",
        "13:00",
        "--called-by",
        "Sam",
    )
    call = cli.ok(
        "calls",
        "add",
        "--rehearsal-id",
        str(rehearsal["id"]),
        "--person-id",
        str(person["id"]),
    )
    assert call["status"] == "called"
    sheet = cli.ok("calls", "sheet", "--id", str(rehearsal["id"]))
    assert sheet["items"][0]["person_code"] == "PER-ADA"
    marked = cli.ok(
        "calls",
        "status",
        "--id",
        str(call["id"]),
        "--status",
        "attended",
        "--arrived-at",
        "09:55",
    )
    assert marked["arrived_at"] == "09:55"
    hours = cli.ok("calls", "hours", "--id", str(production["id"]))
    assert hours["items"][0]["minutes"] == 180
    listed = cli.ok("calls", "list", "--id", str(rehearsal["id"]))
    assert listed["total"] == 1
