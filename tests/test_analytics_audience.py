"""Audience analytics reports."""

from __future__ import annotations

import sqlite3

from conftest import seed_row
from promptbook.analytics_audience import membership_by_tier


def _member(db: sqlite3.Connection, code: str, tier: str, ends: str, fee: int) -> None:
    patron = seed_row(db, "patrons", code=code, name=code)
    seed_row(
        db,
        "memberships",
        patron_id=patron,
        tier=tier,
        starts_on="2027-01-01",
        ends_on=ends,
        fee_cents=fee,
        status="active",
    )


def test_membership_tiers_and_expiry(db: sqlite3.Connection) -> None:
    _member(db, "PAT-1", "friend", "2027-03-20", 3000)
    _member(db, "PAT-2", "friend", "2027-12-31", 3000)
    _member(db, "PAT-3", "patron", "2027-12-31", 12000)
    rows = membership_by_tier(db, as_of="2027-03-01")
    assert rows[0]["tier"] == "friend"
    assert rows[0]["members"] == 2
    assert rows[0]["fees_cents"] == 6000
    assert rows[0]["expiring_soon"] == 1
    assert rows[0]["member_share_bp"] == 6666
    assert membership_by_tier(db, as_of="2026-01-01") == []
