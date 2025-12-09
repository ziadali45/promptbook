"""Depth analytics CLI leaves, split from cli_analytics."""

from __future__ import annotations

from typing import Any

from promptbook import (
    analytics_archive,
    analytics_depth,
    analytics_season,
)
from promptbook.cli_report_leaves import (
    as_of_report_leaf,
    plain_report_leaf,
    window_report_leaf,
)
from promptbook.cli_specs import Leaf

_ROWS: tuple[tuple[Any, str, str, Any, tuple[str, ...]], ...] = (
    (
        plain_report_leaf,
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
    (
        window_report_leaf,
        "depreciation-methods",
        "depreciation by method in a window",
        analytics_depth.depreciation_by_method,
        ("method", "entries", "posted_cents", "reversed_cents", "posted_share_bp"),
    ),
    (
        as_of_report_leaf,
        "privacy-ageing",
        "open privacy requests by kind",
        analytics_depth.privacy_ageing,
        ("kind", "requests", "unverified", "overdue", "earliest_due", "overdue_bp"),
    ),
    (
        plain_report_leaf,
        "gala-donors",
        "auction value concentration by donor",
        analytics_depth.gala_donor_concentration,
        ("donor", "lots", "sold_lots", "reserve_cents", "winning_cents", "winning_share_bp"),
    ),
    (
        as_of_report_leaf,
        "commission-exposure",
        "open commission fees by writer",
        analytics_depth.commission_exposure,
        ("writer", "commissions", "overdue", "fee_cents", "paid_cents", "outstanding_cents"),
    ),
    (
        plain_report_leaf,
        "seat-hold-conversion",
        "seat hold conversion by section",
        analytics_depth.seat_hold_conversion,
        ("section_code", "capacity", "holds", "held_seats", "confirmed_seats", "conversion_bp"),
    ),
    (
        plain_report_leaf,
        "wig-readiness",
        "wearable wig share by production",
        analytics_season.wig_readiness_by_production,
        ("production_code", "wigs", "wearable", "unavailable", "wearable_bp"),
    ),
    (
        plain_report_leaf,
        "musician-exposure",
        "musician fee exposure by production",
        analytics_season.musician_exposure_by_production,
        ("production_code", "engagements", "players", "fee_cents", "outstanding_cents"),
    ),
    (
        plain_report_leaf,
        "effect-risk",
        "approved effects without a passed check",
        analytics_season.effect_risk_by_production,
        ("production_code", "effects", "approved", "unchecked_approved", "unchecked_bp"),
    ),
    (
        as_of_report_leaf,
        "rigging-due",
        "rigging inspections due by venue",
        analytics_season.rigging_due_by_venue,
        ("venue_code", "systems", "in_service", "overdue", "earliest_due_on", "overdue_bp"),
    ),
    (
        plain_report_leaf,
        "surtitle-coverage",
        "ready surtitle scripts by production",
        analytics_season.surtitle_coverage_by_production,
        ("production_code", "scripts", "languages", "ready_scripts", "cues", "ready_bp"),
    ),
    (
        plain_report_leaf,
        "legacy-pipeline",
        "legacy pipeline outstanding by status",
        analytics_season.legacy_pipeline,
        ("status", "pledges", "estimated_cents", "received_cents", "outstanding_cents"),
    ),
    (
        plain_report_leaf,
        "coproduction-recoupment",
        "partner guarantee recoupment by production",
        analytics_archive.coproduction_recoupment_by_production,
        ("production_code", "agreements", "guarantee_cents", "recouped_cents", "recouped_bp"),
    ),
    (
        plain_report_leaf,
        "volunteer-hours",
        "worked volunteer minutes by production",
        analytics_archive.volunteer_hours_by_production,
        ("production_code", "shifts", "worked_shifts", "no_shows", "worked_minutes"),
    ),
    (
        plain_report_leaf,
        "archive-coverage",
        "sealed archive boxes by production",
        analytics_archive.archive_coverage_by_production,
        ("production_code", "boxes", "sealed_boxes", "items", "open_loans", "sealed_bp"),
    ),
    (
        plain_report_leaf,
        "utility-cost",
        "metered utility cost by venue",
        analytics_archive.utility_cost_by_venue,
        ("venue_code", "meters", "readings", "usage_units", "cost_cents", "disputed_bp"),
    ),
)

DEPTH_LEAVES: tuple[Leaf, ...] = tuple(
    builder(name, help_text, fn, fields) for builder, name, help_text, fn, fields in _ROWS
)
