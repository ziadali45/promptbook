"""Marketing analytics reports."""

from __future__ import annotations

import sqlite3

from conftest import make_performance, seed_row
from promptbook.analytics_marketing import (
    asset_approval,
    asset_pipeline_by_kind,
    campaign_return,
    campaign_spend_pace,
    campaign_status_mix,
    channel_efficiency,
    press_conversion,
    press_outlet_yield,
)


def test_campaign_return(db: sqlite3.Connection) -> None:
    campaign = seed_row(
        db,
        "campaigns",
        code="CAMP-1",
        name="Opening",
        starts_on="2027-02-01",
        ends_on="2027-03-01",
        budget_cents=10000,
        status="live",
    )
    seed_row(
        db,
        "campaign_spend",
        campaign_id=campaign,
        channel="social",
        spent_on="2027-02-10",
        amount_cents=4000,
        attributed_cents=9000,
    )
    rows = campaign_return(db)
    assert rows[0]["budget_used_bp"] == 4000
    assert rows[0]["return_bp"] == 22500


def test_press_conversion(db: sqlite3.Connection) -> None:
    _production, perf = make_performance(db)
    for reviewer, status, quote in (
        ("Ana", "attended", "Superb"),
        ("Ben", "declined", ""),
    ):
        seed_row(
            db,
            "press_invitations",
            performance_id=perf,
            outlet="Gazette",
            reviewer=reviewer,
            seats=2,
            status=status,
            quote=quote,
        )
    rows = press_conversion(db, since="2027-03-01", until="2027-03-31")
    assert rows[0]["attendance_bp"] == 5000
    assert rows[0]["quotes"] == 1


def test_asset_approval(db: sqlite3.Connection) -> None:
    for code, status in (("AST-1", "approved"), ("AST-2", "draft")):
        seed_row(
            db,
            "assets",
            code=code,
            kind="poster",
            title=code,
            status=status,
            approved_by="sam" if status == "approved" else "",
        )
    assets = asset_approval(db)
    assert assets[0]["approved_bp"] == 5000
    assert assets[0]["signed_off"] == 1


def test_channel_efficiency(db: sqlite3.Connection) -> None:
    campaign = seed_row(
        db,
        "campaigns",
        code="CAMP-2",
        name="Tour",
        starts_on="2027-02-01",
        ends_on="2027-03-01",
        budget_cents=20000,
        status="live",
    )
    seed_row(
        db,
        "campaign_spend",
        campaign_id=campaign,
        channel="print",
        spent_on="2027-02-10",
        amount_cents=2000,
        attributed_cents=1000,
    )
    channels = channel_efficiency(db, since="2027-02-01", until="2027-02-28")
    assert channels[0]["return_bp"] == 5000
    assert channels[0]["campaigns"] == 1


def test_campaign_spend_pace(db: sqlite3.Connection) -> None:
    campaign = seed_row(
        db,
        "campaigns",
        code="CAMP-3",
        name="Pace",
        starts_on="2027-02-01",
        ends_on="2027-03-01",
        budget_cents=20000,
        status="live",
    )
    seed_row(
        db,
        "campaign_spend",
        campaign_id=campaign,
        channel="social",
        spent_on="2027-02-03",
        amount_cents=1500,
        attributed_cents=3000,
    )
    pace = campaign_spend_pace(db, since="2027-02-01", until="2027-02-28")
    assert pace[0]["cumulative_spent_cents"] == 1500
    assert pace[0]["attributed_cents"] == 3000


def test_asset_pipeline_by_kind(db: sqlite3.Connection) -> None:
    show_id, _perf = make_performance(db, capacity=40)
    for code, status in (
        ("AST-1", "approved"),
        ("AST-2", "published"),
        ("AST-3", "draft"),
        ("AST-4", "in_review"),
    ):
        seed_row(
            db, "assets", production_id=show_id, code=code, kind="poster", title=code, status=status
        )
    pipeline = asset_pipeline_by_kind(db)
    assert pipeline[0]["assets"] == 4
    assert pipeline[0]["approved_bp"] == 5000
    assert pipeline[0]["drafts"] == 1


def test_press_outlet_yield(db: sqlite3.Connection) -> None:
    _show, perf = make_performance(db, capacity=50)
    for status in ("attended", "attended", "attended", "no_show"):
        seed_row(
            db,
            "press_invitations",
            performance_id=perf,
            outlet="Daily Stage",
            reviewer="Rae",
            seats=2,
            status=status,
        )
    outlets = press_outlet_yield(db, since="2027-03-01", until="2027-03-31")
    assert outlets[0]["attendance_bp"] == 7500
    assert outlets[0]["seats_offered"] == 8


def test_campaign_status_mix(db: sqlite3.Connection) -> None:
    show_id, _perf = make_performance(db, capacity=30)
    for code, status, budget in (("CAMP-L", "live", 30000), ("CAMP-P", "planned", 10000)):
        seed_row(
            db,
            "campaigns",
            production_id=show_id,
            code=code,
            name=code,
            status=status,
            starts_on="2027-02-01",
            ends_on="2027-03-01",
            budget_cents=budget,
        )
    statuses = campaign_status_mix(db)
    by_status = {entry["status"]: entry for entry in statuses}
    assert by_status["live"]["budget_share_bp"] == 7500
