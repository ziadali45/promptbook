"""CLI exit-code contract and record primitives."""

from __future__ import annotations

import sqlite3

import pytest
from conftest import CliRunner, act, make_person, make_production, raises_code
from promptbook.cli_core import require_conn
from promptbook.errors import PromptbookError
from promptbook.family import Family
from promptbook.people import Person
from promptbook.record import filtered_page, get_record
from promptbook.reporting import grouped_count


def test_cli_exit_codes(
    cli: CliRunner, capsys: pytest.CaptureFixture[str]
) -> None:
    cli.ok("init", capsys=capsys)
    error = cli.fails(
        1, "productions", "show", "--id", "999", capsys=capsys
    )
    assert error["error"] == "production_not_found"
    cli.ok(
        "productions", "add", "--code", "PROD-A", "--title", "A",
        capsys=capsys,
    )
    error = cli.fails(
        1, "productions", "add", "--code", "PROD-A", "--title", "B",
        capsys=capsys,
    )
    assert error["error"] == "production_exists"
    error = cli.fails(
        2, "productions", "add", "--code", "bad code", "--title", "B",
        capsys=capsys,
    )
    assert error["error"] == "code_invalid"
    metrics = cli.ok("metrics", capsys=capsys)
    assert "promptbook_commands_total" in metrics["metrics"]


def test_require_conn() -> None:
    with pytest.raises(PromptbookError) as caught:
        require_conn(None)
    assert caught.value.code == "database_required"
