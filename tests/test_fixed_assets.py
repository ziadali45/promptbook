"""Fixed assets and depreciation entries."""

from __future__ import annotations

import sqlite3

from conftest import act, raises_code
from promptbook.fixed_assets import FixedAsset, create_asset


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
