"""Depth analytics CLI leaves, split from cli_analytics."""

from __future__ import annotations

from promptbook import (
    analytics_audience,
    analytics_company,
    analytics_depth,
    analytics_finance,
    analytics_funding,
    analytics_inventory,
    analytics_marketing,
    analytics_operations,
    analytics_patrons,
    analytics_people,
    analytics_planning,
    analytics_production,
    analytics_sales,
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


SALES_LEAVES: tuple[Leaf, ...] = (
    window_report_leaf(
        "capacity",
        "seats offered and sold by production",
        analytics_sales.capacity_by_production,
        ("production_id", "title", "performances", "seats_offered", "seats_sold", "fill_bp"),
    ),
    window_report_leaf(
        "sales-channels",
        "ticket revenue by sales channel",
        analytics_sales.sales_by_channel,
        ("channel", "orders", "seats", "revenue_cents", "refunded_cents", "revenue_share_bp"),
    ),
    plain_report_leaf(
        "readiness",
        "readiness completion by production",
        analytics_production.readiness_by_production,
        ("production_id", "title", "items", "done_items", "blocked_items", "ready_bp"),
    ),
    as_of_report_leaf(
        "milestones",
        "milestone health by production",
        analytics_production.milestone_health,
        ("production_id", "title", "milestones", "reached", "missed", "overdue", "reached_bp"),
    ),
    as_of_report_leaf(
        "receivables",
        "outstanding invoices by customer",
        analytics_finance.receivables_by_customer,
        ("customer", "invoices", "outstanding_cents", "overdue_cents", "overdue_bp"),
    ),
    as_of_report_leaf(
        "payables",
        "outstanding bills by supplier",
        analytics_finance.payables_by_supplier,
        ("supplier", "bills", "outstanding_cents", "overdue_cents", "disputed_bills"),
    ),
    as_of_report_leaf(
        "memberships",
        "active memberships by tier",
        analytics_audience.membership_by_tier,
        ("tier", "members", "fees_cents", "expiring_soon", "member_share_bp"),
    ),
)


PRODUCTION_LEAVES: tuple[Leaf, ...] = (
    plain_report_leaf(
        "contract-fees",
        "contract fee exposure by person",
        analytics_people.contract_fees_by_person,
        ("person_id", "name", "contracts", "fees_cents", "fee_share_bp"),
    ),
    plain_report_leaf(
        "tour-stops",
        "guarantee versus box office per tour stop",
        analytics_touring.tour_stop_economics,
        ("tour_code", "city", "guarantee_cents", "box_office_cents", "company_share_cents"),
    ),
    plain_report_leaf(
        "props",
        "prop utilisation by category",
        analytics_inventory.prop_utilisation,
        ("category", "owned", "committed", "free", "utilisation_bp"),
    ),
    plain_report_leaf(
        "campaigns",
        "campaign spend versus attributed revenue",
        analytics_marketing.campaign_return,
        ("code", "budget_cents", "spent_cents", "attributed_cents", "return_bp"),
    ),
    plain_report_leaf(
        "budget-burn",
        "budget burn by production",
        analytics_production.budget_burn_by_production,
        ("production_id", "title", "planned_cents", "actual_cents", "burn_bp"),
    ),
    plain_report_leaf(
        "risk-exposure",
        "open risk exposure by production",
        analytics_production.risk_exposure_by_production,
        ("production_id", "title", "open_risks", "exposure", "worst_score", "unowned"),
    ),
)
