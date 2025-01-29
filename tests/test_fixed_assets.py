"""Fixed assets and depreciation entries."""

from __future__ import annotations

import sqlite3
from typing import Any

from conftest import CliRunner, act, raises_code
from promptbook.fixed_assets import (
    FixedAsset,
    create_asset,
    depreciation_due,
    get_asset,
    post_entry,
    register_by_category,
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


def test_asset_disposal_and_reports(db: sqlite3.Connection) -> None:
    lighting_desk = _lighting_desk(db)
    act(
        post_entry,
        db,
        lighting_desk.id,
        period_on="2026-01-31",
        amount_cents=10000,
    )
    register_rows = register_by_category(db)
    assert register_rows[0]["category"] == "lighting"
    assert register_rows[0]["book_value_cents"] == 110000
    due_rows = depreciation_due(db, as_of="2026-03-01")
    assert due_rows[0]["asset_code"] == "FA-DESK"
    assert due_rows[0]["depreciable_cents"] == 90000
    assert due_rows[0]["days_since_entry"] == 29
    with raises_code("asset_disposed_on_required"):
        act(set_asset_status, db, lighting_desk.id, status="disposed")
    with raises_code("asset_disposed_before_acquired"):
        act(
            set_asset_status,
            db,
            lighting_desk.id,
            status="disposed",
            disposed_on="2025-01-01",
        )
    disposed_desk = act(
        set_asset_status,
        db,
        lighting_desk.id,
        status="disposed",
        disposed_on="2026-03-01",
    )
    assert disposed_desk.disposed_on == "2026-03-01"
    with raises_code("asset_not_depreciable"):
        act(
            post_entry,
            db,
            lighting_desk.id,
            period_on="2026-03-31",
            amount_cents=10000,
        )


def _cli_asset(cli: CliRunner) -> dict[str, Any]:
    return cli.ok(
        "fixed-assets",
        "add",
        "--code",
        "FA-CLI",
        "--name",
        "Cli desk",
        "--category",
        "lighting",
        "--acquired-on",
        "2026-01-15",
        "--cost-cents",
        "1200.00",
        "--residual-cents",
        "200.00",
    )


def test_fixed_asset_cli_depreciation(cli: CliRunner) -> None:
    cli_asset = _cli_asset(cli)
    assert cli_asset["cost_cents"] == 120000
    cli_entry = cli.ok(
        "depreciation-entries",
        "add",
        "--id",
        str(cli_asset["id"]),
        "--period-on",
        "2026-01-31",
        "--amount-cents",
        "100.00",
    )
    assert cli_entry["amount_cents"] == 10000
    register_rows = cli.ok("fixed-assets", "register")
    assert register_rows["items"][0]["book_value_cents"] == 110000
    due_rows = cli.ok("fixed-assets", "due", "--as-of", "2026-03-01")
    assert due_rows["items"][0]["depreciable_cents"] == 90000
    reversed_entry = cli.ok(
        "depreciation-entries",
        "reverse",
        "--id",
        str(cli_entry["id"]),
    )
    assert reversed_entry["status"] == "reversed"
