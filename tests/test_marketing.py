"""Marketing: campaigns, press, assets."""

from __future__ import annotations

import sqlite3

from conftest import CliRunner, act, make_performance, raises_code
from promptbook.marketing import (
    campaign_summary,
    channel_report,
    create_campaign,
    record_spend,
    set_campaign_status,
)
from promptbook.press import (
    create_asset,
    invite_press,
    press_quotes,
    set_asset_status,
    set_press_invitation_status,
    update_press_invitation,
)


def test_campaign_spend_budget(db: sqlite3.Connection) -> None:
    campaign = act(
        create_campaign,
        db,
        starts_on="2027-02-01",
        ends_on="2027-03-31",
        code="CAMP-SPRING",
        name="Spring",
        budget_cents="1000.00",
    )
    with raises_code("campaign_not_live"):
        act(
            record_spend,
            db,
            campaign.id,
            spent_on="2027-02-10",
            channel="social",
            amount_cents="100.00",
        )
    act(set_campaign_status, db, campaign.id, status="live")
    act(
        record_spend,
        db,
        campaign.id,
        spent_on="2027-02-10",
        channel="social",
        amount_cents="400.00",
        attributed_cents="900.00",
    )
    with raises_code("campaign_over_budget"):
        act(
            record_spend,
            db,
            campaign.id,
            spent_on="2027-02-11",
            channel="print",
            amount_cents="700.00",
        )
    assert channel_report(db, campaign.id)[0]["channel"] == "social"
    summary = campaign_summary(db, campaign.id)
    assert summary["remaining_cents"] == 60000


def test_press_and_assets(db: sqlite3.Connection, cli: CliRunner) -> None:
    marketing_production, marketing_performance = make_performance(db)
    invite = act(invite_press, db, marketing_performance, outlet="Daily Stage", reviewer="Jo")
    with raises_code("press_already_invited"):
        act(invite_press, db, marketing_performance, outlet="Daily Stage")
    act(set_press_invitation_status, db, invite.id, status="confirmed")
    act(set_press_invitation_status, db, invite.id, status="attended")
    act(update_press_invitation, db, invite.id, quote="A triumph")
    assert press_quotes(db, marketing_production)[0]["quote"] == "A triumph"
    asset = act(create_asset, db, code="AST-POSTER", kind="poster", title="Poster")
    act(set_asset_status, db, asset.id, status="in_review")
    with raises_code("asset_approver_required"):
        act(set_asset_status, db, asset.id, status="approved")
    approved = act(set_asset_status, db, asset.id, status="approved", approved_by="Sam")
    assert approved.approved_by == "Sam"
    created = cli.ok(
        "campaigns",
        "add",
        "--code",
        "CAMP-CLI",
        "--name",
        "CLI",
        "--starts-on",
        "2027-02-01",
        "--ends-on",
        "2027-03-01",
        "--budget-cents",
        "500.00",
    )
    assert created["status"] == "planned"
