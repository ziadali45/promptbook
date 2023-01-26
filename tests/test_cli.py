"""CLI round trips through the real parser and database."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest

from promptbook.cli import main


class CliRunner:
    def __init__(self, database: Path) -> None:
        self.database = str(database)

    def ok(self, *args: str, capsys: pytest.CaptureFixture[str]) -> Any:
        code = main(["--database", self.database, *args])
        out = capsys.readouterr().out
        assert code == 0, out
        return json.loads(out)


@pytest.fixture()
def cli(tmp_path: Path) -> CliRunner:
    return CliRunner(tmp_path / "promptbook.db")


# fmt: off
def test_cli_round_trip(
        cli: CliRunner,
        capsys: pytest.CaptureFixture[str]) -> None:
    assert cli.ok("init", capsys=capsys)["initialised"] is True
    production = cli.ok(
        "productions", "add", "--code", "PROD-HAMLET",
        "--title", "Hamlet", "--playwright",
        "William Shakespeare", "--opens-on", "2027-03-01",
        "--closes-on", "2027-03-20", capsys=capsys)
    assert cli.ok("productions", "list", "--active", "yes",
                  "--status", "planned",
                  capsys=capsys)["total"] == 1
    assert cli.ok("productions", "show", "--id",
                  str(production["id"]),
                  capsys=capsys)["code"] == "PROD-HAMLET"
    cli.ok("productions", "status", "--id",
           str(production["id"]), "--status", "casting",
           capsys=capsys)
    person = cli.ok("people", "add", "--code", "PER-ADA",
                    "--name", "Ada Lovelace", "--kind", "actor",
                    capsys=capsys)
    assert cli.ok("people", "list", "--kind", "actor",
                  capsys=capsys)["total"] == 1
    cli.ok("rehearsals", "schedule", "--id",
           str(production["id"]), "--rehearsal-on",
           "2027-02-01", "--starts-at", "18:00", "--ends-at",
           "21:00", "--venue", "Studio 1", "--called-by", "sam",
           capsys=capsys)
    assert cli.ok("rehearsals", "list", "--id",
                  str(production["id"]),
                  capsys=capsys)["total"] == 1
    assert person["code"] == "PER-ADA"
# fmt: on
