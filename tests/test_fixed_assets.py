"""Fixed assets and depreciation entries."""

from __future__ import annotations

import sqlite3

from conftest import act, raises_code
from promptbook.fixed_assets import (
    FixedAsset,
    create_asset,
    get_asset,
    post_entry,
    reverse_entry,
    set_asset_status,
)


def _lighting_desk(conn: sqlite3.Connection) -> FixedAsset:
    return act(
        create_asset,
        conn,
        code="FA-DESK",
        name="Lighting desk",
        category="lighting",
        location="Booth",
        acquired_on="2026-01-15",
        cost_cents=120000,
        residual_cents=20000,
        useful_life_months=60,
    )


def test_asset_creation_guards(db: sqlite3.Connection) -> None:
    lighting_desk = _lighting_desk(db)
    assert lighting_desk.status == "in_use"
    assert lighting_desk.book_value_cents == 120000
    assert lighting_desk.depreciable_cents == 100000
    with raises_code("asset_cost_required"):
        act(
            create_asset,
            db,
            code="FA-FREE",
            name="Donated chair",
            acquired_on="2026-02-01",
        )
    with raises_code("asset_residual_over_cost"):
        act(
            create_asset,
            db,
            code="FA-OVER",
            name="Overvalued rig",
            acquired_on="2026-02-01",
            cost_cents=10000,
            residual_cents=20000,
        )


def test_depreciation_posts_and_reverses(db: sqlite3.Connection) -> None:
    lighting_desk = _lighting_desk(db)
    with raises_code("depreciation_before_acquired"):
        act(
            post_entry,
            db,
            lighting_desk.id,
            period_on="2025-12-31",
            amount_cents=10000,
        )
    january_entry = act(
        post_entry,
        db,
        lighting_desk.id,
        period_on="2026-01-31",
        amount_cents=10000,
    )
    assert january_entry.status == "posted"
    assert get_asset(db, lighting_desk.id).accumulated_cents == 10000
    with raises_code("depreciation_period_duplicate"):
        act(
            post_entry,
            db,
            lighting_desk.id,
            period_on="2026-01-31",
            amount_cents=5000,
        )
    with raises_code("depreciation_below_residual"):
        act(
            post_entry,
            db,
            lighting_desk.id,
            period_on="2026-02-28",
            amount_cents=90001,
        )
    reversed_entry = act(reverse_entry, db, january_entry.id)
    assert reversed_entry.status == "reversed"
    assert get_asset(db, lighting_desk.id).accumulated_cents == 0
    with raises_code("depreciation_not_posted"):
        act(reverse_entry, db, january_entry.id)
