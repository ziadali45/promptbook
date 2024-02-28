"""CLI hardening: bad input is refused, never a traceback."""

from __future__ import annotations

from conftest import CliRunner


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

