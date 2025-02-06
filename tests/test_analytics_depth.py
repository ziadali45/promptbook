"""Depth analytics reports."""

from __future__ import annotations

import sqlite3

from conftest import make_production, seed_row
from promptbook.analytics_depth import asset_book_by_production, depreciation_by_method


def test_asset_book_and_depreciation(db: sqlite3.Connection) -> None:
    production = make_production(db, code="PROD-ASSETS", title="Asset Show")
    desk = seed_row(
        db,
        "fixed_assets",
        code="FA-DESK",
        name="Desk",
        category="lighting",
        production_id=production.id,
        acquired_on="2026-01-15",
        cost_cents=120000,
        residual_cents=20000,
        accumulated_cents=10000,
        status="in_use",
    )
    seed_row(
        db,
        "depreciation_entries",
        asset_id=desk,
        period_on="2026-01-31",
        amount_cents=10000,
        method="straight_line",
        status="posted",
    )
    seed_row(
        db,
        "depreciation_entries",
        asset_id=desk,
        period_on="2026-02-28",
        amount_cents=5000,
        method="straight_line",
        status="reversed",
    )
    book_rows = asset_book_by_production(db)
    assert book_rows[0]["production_code"] == "PROD-ASSETS"
    assert book_rows[0]["book_value_cents"] == 110000
    assert book_rows[0]["written_down_bp"] == 833
    method_rows = depreciation_by_method(db, since="2026-01-01", until="2026-02-28")
    assert method_rows[0]["posted_cents"] == 10000
    assert method_rows[0]["reversed_cents"] == 5000
    assert method_rows[0]["posted_share_bp"] == 10000
