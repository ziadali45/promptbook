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


def test_analytics_finance_and_people_leaves(cli: CliRunner) -> None:
    receivables = cli.ok("analytics", "receivables", "--as-of", "2027-03-15")
    assert receivables == {"total": 0, "items": []}
    payables = cli.ok("analytics", "payables", "--as-of", "2027-03-15")
    assert payables["total"] == 0
    memberships = cli.ok("analytics", "memberships", "--as-of", "2027-03-15")
    assert memberships["total"] == 0
    cues = cli.ok("analytics", "cues")
    assert cues["total"] == 0
    fees = cli.ok("analytics", "contract-fees")
    assert fees["total"] == 0


def test_analytics_touring_inventory_marketing_leaves(cli: CliRunner) -> None:
    for leaf in ("tour-stops", "props", "campaigns", "budget-burn", "risk-exposure"):
        result = cli.ok("analytics", leaf)
        assert result["total"] == 0, leaf


def test_analytics_dashboard_leaf(cli: CliRunner) -> None:
    cli.ok("productions", "add", "--code", "PROD-DASH", "--title", "Dashboard Show")
    snapshot = cli.ok("analytics", "dashboard", "--as-of", "2027-03-01")
    assert snapshot["open_productions"] == 1
    assert snapshot["ticket_revenue_cents"] == 0
    assert snapshot["as_of"] == "2027-03-01"


def test_analytics_new_report_leaves(cli: CliRunner) -> None:
    demand = cli.ok("analytics", "weekday-demand", "--since", "2027-03-01", "--until", "2027-03-31")
    assert demand["total"] == 0
    ageing = cli.ok("analytics", "invoice-ageing", "--as-of", "2027-03-15")
    assert ageing == {"total": 0, "items": []}
    for leaf in ("guarantees", "reorder", "cover-depth"):
        assert cli.ok("analytics", leaf)["total"] == 0, leaf


def test_analytics_dispute_and_campaign_leaves(cli: CliRunner) -> None:
    disputed = cli.ok("analytics", "disputed-bills", "--as-of", "2027-03-15")
    assert disputed == {"total": 0, "items": []}
    statuses = cli.ok("analytics", "campaign-status")
    assert statuses["total"] == 0
    pressure = cli.ok("analytics", "fitting-pressure", "--as-of", "2027-03-15")
    assert pressure["total"] == 0


def test_analytics_volume_scene_usher_leaves(cli: CliRunner) -> None:
    volume = cli.ok("analytics", "audit-volume", "--since", "2027-03-01", "--until", "2027-03-31")
    assert volume["total"] == 0
    scenes = cli.ok("analytics", "scene-time")
    assert scenes == {"total": 0, "items": []}
    ushers = cli.ok(
        "analytics", "usher-reliability", "--since", "2027-03-01", "--until", "2027-03-31"
    )
    assert ushers["total"] == 0
