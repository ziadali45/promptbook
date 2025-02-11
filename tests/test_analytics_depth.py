"""Depth analytics reports."""

from __future__ import annotations

import sqlite3

from conftest import CliRunner, make_production, seed_row
from promptbook.analytics_depth import (
    asset_book_by_production,
    commission_exposure,
    depreciation_by_method,
    gala_donor_concentration,
    privacy_ageing,
    seat_hold_conversion,
)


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


def test_privacy_ageing_and_gala_donors(db: sqlite3.Connection) -> None:
    seed_row(
        db,
        "privacy_requests",
        code="PRIV-1",
        subject_name="Pat",
        kind="access",
        owner="Sam",
        identity_verified=0,
        received_on="2027-03-01",
        due_on="2027-03-31",
        status="received",
    )
    privacy_rows = privacy_ageing(db, as_of="2027-04-05")
    assert privacy_rows[0]["unverified"] == 1
    assert privacy_rows[0]["overdue"] == 1
    assert privacy_rows[0]["overdue_bp"] == 10000
    gala = seed_row(
        db,
        "gala_events",
        code="GALA-1",
        title="Spring Gala",
        event_on="2027-04-15",
        target_cents=100000,
        raised_cents=75000,
        status="open",
    )
    seed_row(
        db,
        "auction_lots",
        event_id=gala,
        donor="Poster Donor",
        title="Poster",
        reserve_cents=50000,
        winning_bid_cents=75000,
        winner="Bidder",
        status="sold",
    )
    donor_rows = gala_donor_concentration(db)
    assert donor_rows[0]["sold_lots"] == 1
    assert donor_rows[0]["winning_cents"] == 75000
    assert donor_rows[0]["winning_share_bp"] == 10000


def test_commission_exposure(db: sqlite3.Connection) -> None:
    seed_row(
        db,
        "commissions",
        code="COM-1",
        title="New Play",
        writer="Writer One",
        fee_cents=100000,
        paid_cents=25000,
        commissioned_on="2027-01-01",
        delivery_due_on="2027-03-01",
        status="drafting",
    )
    commission_rows = commission_exposure(db, as_of="2027-03-10")
    assert commission_rows[0]["overdue"] == 1
    assert commission_rows[0]["outstanding_cents"] == 75000
    assert commission_rows[0]["paid_bp"] == 2500


def test_seat_hold_conversion(db: sqlite3.Connection) -> None:
    venue = seed_row(db, "venues", code="VEN-1", name="Grand", capacity=100)
    section = seed_row(
        db,
        "seat_sections",
        code="STALLS",
        venue_id=venue,
        name="Stalls",
        capacity=50,
        price_cents=2500,
        active=1,
    )
    production = make_production(db, code="PROD-SEATS", title="Seat Show")
    performance = seed_row(
        db,
        "performances",
        production_id=production.id,
        venue_id=venue,
        performance_on="2027-03-20",
        starts_at="19:30",
        capacity=100,
        status="scheduled",
    )
    seed_row(
        db,
        "seat_holds",
        section_id=section,
        performance_id=performance,
        holder="Group",
        seats=10,
        held_on="2027-03-01",
        expires_on="2027-03-10",
        status="confirmed",
    )
    seed_row(
        db,
        "seat_holds",
        section_id=section,
        performance_id=performance,
        holder="School",
        seats=10,
        held_on="2027-03-01",
        expires_on="2027-03-10",
        status="expired",
    )
    hold_rows = seat_hold_conversion(db)
    assert hold_rows[0]["confirmed_seats"] == 10
    assert hold_rows[0]["lapsed_seats"] == 10
    assert hold_rows[0]["conversion_bp"] == 5000


def test_depth_analytics_cli(cli: CliRunner) -> None:
    cli.ok(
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
    asset_rows = cli.ok("analytics", "asset-book")
    assert asset_rows["items"][0]["production_code"] == "unassigned"
    assert asset_rows["items"][0]["book_value_cents"] == 120000
    cli.ok(
        "privacy-requests",
        "add",
        "--code",
        "PRIV-CLI",
        "--subject-name",
        "Pat Patron",
        "--kind",
        "access",
        "--received-on",
        "2027-03-01",
        "--due-on",
        "2027-03-31",
    )
    privacy_rows = cli.ok("analytics", "privacy-ageing", "--as-of", "2027-04-05")
    assert privacy_rows["items"][0]["kind"] == "access"
    assert privacy_rows["items"][0]["overdue"] == 1
