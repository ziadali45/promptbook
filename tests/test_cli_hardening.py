"""CLI hardening: bad input is refused, never a traceback."""

from __future__ import annotations

import pytest

from conftest import CliRunner
from promptbook.cli import main


def test_analytics_limit_refused(cli: CliRunner) -> None:
    error = cli.fails(
        2,
        "analytics",
        "attendance",
        "--since",
        "2027-03-01",
        "--until",
        "2027-03-31",
        "--limit",
        "0",
    )
    assert error["error"] == "limit_invalid"
    ok = cli.ok(
        "analytics",
        "attendance",
        "--since",
        "2027-03-01",
        "--until",
        "2027-03-31",
        "--limit",
        "5",
    )
    assert ok["total"] == 0


def test_sellout_missing_performance(cli: CliRunner) -> None:
    error = cli.fails(1, "analytics", "sellout", "--id", "9999", "--as-of", "2027-03-01")
    assert error["error"] == "performance_not_found"


@pytest.mark.parametrize(
    "argv",
    [
        ["analytics", "capacity", "--since", "not-a-date", "--until", "2027-03-31"],
        ["analytics", "milestones", "--as-of", "2027-13-01"],
        ["productions", "add", "--code", "lower case!", "--title", "X"],
    ],
)
def test_bad_input_exit_two(cli: CliRunner, argv: list[str]) -> None:
    code, _payload, err = cli.run(*argv)
    assert code == 2
    assert "Traceback" not in err


def test_unknown_command_is_argparse_error(tmp_path: object) -> None:
    with pytest.raises(SystemExit) as caught:
        main(["--database", ":memory:", "no-such-group"])
    assert caught.value.code == 2


def test_invalid_choice_is_argparse_exit_two() -> None:
    with pytest.raises(SystemExit) as caught:
        main(
            [
                "--database",
                ":memory:",
                "people",
                "add",
                "--code",
                "PER-X",
                "--name",
                "X",
                "--kind",
                "alien",
            ]
        )
    assert caught.value.code == 2


def test_explicit_zero_not_silently_defaulted(cli: CliRunner) -> None:
    error = cli.fails(2, "reports", "cashflow", "--as-of", "2027-03-01", "--weeks", "0")
    assert error["error"] == "weeks_invalid"
