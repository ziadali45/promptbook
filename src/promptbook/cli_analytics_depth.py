"""Depth analytics CLI leaves, split from cli_analytics."""

from __future__ import annotations

from promptbook import analytics_company, analytics_depth, analytics_season
from promptbook.cli_report_leaves import (
    as_of_report_leaf,
    plain_report_leaf,
    window_report_leaf,
)
from promptbook.cli_specs import Leaf

DEPTH_LEAVES: tuple[Leaf, ...] = (
    plain_report_leaf(
        "asset-book",
        "fixed asset book value by production",
        analytics_depth.asset_book_by_production,
        (
            "production_code",
            "assets",
            "cost_cents",
            "accumulated_cents",
            "book_value_cents",
            "written_down_bp",
        ),
    ),
    window_report_leaf(
        "depreciation-methods",
        "depreciation by method in a window",
        analytics_depth.depreciation_by_method,
        ("method", "entries", "posted_cents", "reversed_cents", "posted_share_bp"),
    ),
    as_of_report_leaf(
        "privacy-ageing",
        "open privacy requests by kind",
        analytics_depth.privacy_ageing,
        ("kind", "requests", "unverified", "overdue", "earliest_due", "overdue_bp"),
    ),
    plain_report_leaf(
        "gala-donors",
        "auction value concentration by donor",
        analytics_depth.gala_donor_concentration,
        ("donor", "lots", "sold_lots", "reserve_cents", "winning_cents", "winning_share_bp"),
    ),
    as_of_report_leaf(
        "commission-exposure",
        "open commission fees by writer",
        analytics_depth.commission_exposure,
        ("writer", "commissions", "overdue", "fee_cents", "paid_cents", "outstanding_cents"),
    ),
    plain_report_leaf(
        "seat-hold-conversion",
        "seat hold conversion by section",
        analytics_depth.seat_hold_conversion,
        ("section_code", "capacity", "holds", "held_seats", "confirmed_seats", "conversion_bp"),
    ),
    plain_report_leaf(
        "wig-readiness",
        "wearable wig share by production",
        analytics_season.wig_readiness_by_production,
        ("production_code", "wigs", "wearable", "unavailable", "wearable_bp"),
    ),
    plain_report_leaf(
        "musician-exposure",
        "musician fee exposure by production",
        analytics_season.musician_exposure_by_production,
        ("production_code", "engagements", "players", "fee_cents", "outstanding_cents"),
    ),
)


COMPANY_LEAVES: tuple[Leaf, ...] = (
    window_report_leaf(
        "audition-funnel",
        "audition conversion by production",
        analytics_company.audition_funnel,
        ("production_id", "title", "booked", "seen", "offered", "seen_bp"),
    ),
    window_report_leaf(
        "payroll-trend",
        "payroll cost by month",
        analytics_company.payroll_cost_trend,
        ("month", "runs", "lines", "gross_cents", "net_cents"),
    ),
    as_of_report_leaf(
        "voucher-breakage",
        "expired unspent voucher balance",
        lambda conn, as_of: [analytics_company.voucher_breakage(conn, as_of=as_of)],
        ("vouchers", "face_cents", "expired_balance_cents", "breakage_bp"),
    ),
    as_of_report_leaf(
        "insurance-exposure",
        "cover and open claims by kind",
        analytics_company.insurance_exposure,
        ("kind", "policies", "cover_cents", "open_claim_cents", "open_claims"),
    ),
    plain_report_leaf(
        "literary-pipeline",
        "submissions by reading status",
        analytics_company.literary_pipeline,
        ("status", "submissions", "reports", "mean_score", "share_bp"),
    ),
    window_report_leaf(
        "workshop-fill",
        "workshop places against capacity",
        analytics_company.workshop_fill,
        ("workshop_id", "code", "session_on", "capacity", "booked_places", "fill_bp"),
    ),
    plain_report_leaf(
        "storage-pressure",
        "storage use against capacity",
        analytics_company.storage_pressure,
        ("unit_id", "code", "capacity_items", "held_items", "used_bp"),
    ),
    as_of_report_leaf(
        "key-risk",
        "keys out, overdue, and lost",
        lambda conn, as_of: [analytics_company.key_risk(conn, as_of=as_of)],
        ("keys", "copies", "copies_out", "copies_lost", "overdue", "out_bp"),
    ),
    plain_report_leaf(
        "sponsor-pipeline",
        "sponsor pledges by status",
        analytics_company.sponsor_pipeline,
        ("status", "sponsors", "pledged_cents", "received_cents", "promised_benefits"),
    ),
)
