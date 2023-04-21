"""CLI round trips through the real parser and database."""

from __future__ import annotations

from conftest import CliRunner


# fmt: off
def test_cli_round_trip(cli: CliRunner) -> None:
    assert cli.ok("init")["initialised"] is True
    production = cli.ok(
        "productions", "add", "--code", "PROD-HAMLET",
        "--title", "Hamlet", "--playwright",
        "William Shakespeare", "--opens-on", "2027-03-01",
        "--closes-on", "2027-03-20")
    assert cli.ok("productions", "list", "--active", "yes",
                  "--status", "planned",
                  )["total"] == 1
    assert cli.ok("productions", "show", "--id",
                  str(production["id"]),
                  )["code"] == "PROD-HAMLET"
    cli.ok("productions", "status", "--id",
           str(production["id"]), "--status", "casting",
           )
    person = cli.ok("people", "add", "--code", "PER-ADA",
                    "--name", "Ada Lovelace", "--kind", "actor",
                    )
    assert cli.ok("people", "list", "--kind", "actor",
                  )["total"] == 1
    cli.ok("rehearsals", "schedule", "--id",
           str(production["id"]), "--rehearsal-on",
           "2027-02-01", "--starts-at", "18:00", "--ends-at",
           "21:00", "--venue", "Studio 1", "--called-by", "sam",
           )
    assert cli.ok("rehearsals", "list", "--id",
                  str(production["id"]),
                  )["total"] == 1
    assert person["code"] == "PER-ADA"
# fmt: on
