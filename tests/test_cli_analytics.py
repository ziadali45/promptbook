"""Analytics CLI leaves through the real parser."""

from __future__ import annotations

from conftest import CliRunner


def test_analytics_capacity_and_readiness(cli: CliRunner) -> None:
    cli.ok("productions", "add", "--code", "PROD-HAMLET", "--title", "Hamlet")
    capacity = cli.ok("analytics", "capacity", "--since", "2027-03-01", "--until", "2027-03-31")
    assert capacity["total"] == 0
    readiness = cli.ok("analytics", "readiness")
    assert readiness["items"][0]["title"] == "Hamlet"
    assert readiness["items"][0]["ready_bp"] == 0
    channels = cli.ok(
        "analytics", "sales-channels", "--since", "2027-03-01", "--until", "2027-03-31"
    )
    assert channels["total"] == 0
    milestones = cli.ok("analytics", "milestones", "--as-of", "2027-03-15")
    assert milestones["items"][0]["overdue"] == 0


def test_analytics_window_refused(cli: CliRunner) -> None:
    error = cli.fails(2, "analytics", "capacity", "--since", "2027-03-31", "--until", "2027-03-01")
    assert error["error"] == "window_inverted"
