"""Depth analytics CLI leaves, split from cli_analytics."""

from __future__ import annotations

from promptbook import (
    analytics_depth,
    analytics_funding,
    analytics_inventory,
    analytics_marketing,
    analytics_operations,
    analytics_patrons,
    analytics_planning,
    analytics_season,
    analytics_technical,
    analytics_touring,
    analytics_workforce,
)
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
    plain_report_leaf(
        "effect-risk",
        "approved effects without a passed check",
        analytics_season.effect_risk_by_production,
        ("production_code", "effects", "approved", "unchecked_approved", "unchecked_bp"),
    ),
    as_of_report_leaf(
        "rigging-due",
        "rigging inspections due by venue",
        analytics_season.rigging_due_by_venue,
        ("venue_code", "systems", "in_service", "overdue", "earliest_due_on", "overdue_bp"),
    ),
    plain_report_leaf(
        "surtitle-coverage",
        "ready surtitle scripts by production",
        analytics_season.surtitle_coverage_by_production,
        ("production_code", "scripts", "languages", "ready_scripts", "cues", "ready_bp"),
    ),
    plain_report_leaf(
        "legacy-pipeline",
        "legacy pipeline outstanding by status",
        analytics_season.legacy_pipeline,
        ("status", "pledges", "estimated_cents", "received_cents", "outstanding_cents"),
    ),
    plain_report_leaf(
        "coproduction-recoupment",
        "partner guarantee recoupment by production",
        analytics_season.coproduction_recoupment_by_production,
        ("production_code", "agreements", "guarantee_cents", "recouped_cents", "recouped_bp"),
    ),
    plain_report_leaf(
        "volunteer-hours",
        "worked volunteer minutes by production",
        analytics_season.volunteer_hours_by_production,
        ("production_code", "shifts", "worked_shifts", "no_shows", "worked_minutes"),
    ),
    plain_report_leaf(
        "archive-coverage",
        "sealed archive boxes by production",
        analytics_season.archive_coverage_by_production,
        ("production_code", "boxes", "sealed_boxes", "items", "open_loans", "sealed_bp"),
    ),
)


OPERATIONS_LEAVES: tuple[Leaf, ...] = (
    as_of_report_leaf(
        "disputed-bills",
        "disputed supplier bills by supplier",
        analytics_funding.disputed_bill_exposure,
        ("supplier", "bills", "disputed_cents", "earliest_due", "dispute_share_bp"),
    ),
    plain_report_leaf(
        "campaign-status",
        "campaign budgets by lifecycle status",
        analytics_marketing.campaign_status_mix,
        ("status", "campaigns", "budget_cents", "productions", "budget_share_bp"),
    ),
    as_of_report_leaf(
        "fitting-pressure",
        "open costume fittings by production",
        analytics_inventory.fitting_due_pressure,
        ("title", "open_fittings", "in_alterations", "overdue", "overdue_bp"),
    ),
    window_report_leaf(
        "audit-volume",
        "audit events per day",
        analytics_operations.audit_daily_volume,
        ("day", "events", "actors", "entities", "event_share_bp"),
    ),
    plain_report_leaf(
        "scene-time",
        "estimated running time by production",
        analytics_planning.scene_running_time,
        ("title", "scenes", "estimated_minutes", "cut_scenes", "staged_bp"),
    ),
    window_report_leaf(
        "usher-reliability",
        "usher no-shows against worked shifts",
        analytics_patrons.usher_no_show_rate,
        ("name", "worked", "no_shows", "shifts", "no_show_bp"),
    ),
)


COVERAGE_LEAVES: tuple[Leaf, ...] = (
    as_of_report_leaf(
        "invoice-ageing",
        "open receivables by days past due",
        analytics_funding.invoice_ageing_buckets,
        ("bucket", "invoices", "outstanding_cents", "share_bp"),
    ),
    plain_report_leaf(
        "guarantees",
        "box office against tour guarantees",
        analytics_touring.guarantee_coverage,
        ("tour_code", "city", "guarantee_cents", "box_office_cents", "coverage_bp"),
    ),
    plain_report_leaf(
        "reorder",
        "consumables at or below reorder level",
        analytics_technical.consumable_reorder_urgency,
        ("code", "name", "stock", "reorder_level", "shortfall", "empty"),
    ),
    plain_report_leaf(
        "cover-depth",
        "understudy cover by production",
        analytics_workforce.cover_depth_by_production,
        ("title", "roles", "covered_roles", "covers", "cover_bp"),
    ),
)
