"""Marketing analytics reports."""

from __future__ import annotations

import sqlite3

from conftest import seed_row
from promptbook.analytics_marketing import campaign_return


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
