"""Marketing: campaigns, press, assets."""

from __future__ import annotations

import sqlite3

from conftest import CliRunner, act, make_performance, raises_code
from promptbook.marketing import (
    campaign_summary,
    channel_report,
    create_asset,
    create_campaign,
    invite_press,
    press_quotes,
    record_spend,
    set_asset_status,
    set_campaign_status,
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
