"""CLI leaves for cross-production analytics reports."""

from __future__ import annotations

from promptbook import (
    analytics_audience,
    analytics_boxoffice,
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
    analytics_technical,
    analytics_touring,
    analytics_workforce,
)
from promptbook.cli_core import list_result
from promptbook.cli_core import require_conn as _conn
from promptbook.cli_report_leaves import (
    as_of_report_leaf,
    plain_report_leaf,
    window_report_leaf,
)
from promptbook.cli_specs import ID, Leaf, args_with, defaulted

ANALYTICS_LEAVES: tuple[Leaf, ...] = (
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
    plain_report_leaf(
        "cues",
        "cue readiness by production and kind",
        analytics_technical.cue_readiness,
        ("production_id", "title", "kind", "cues", "ready_cues", "draft_cues", "ready_bp"),
    ),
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
    (
        "attendance",
        "rehearsal attendance by person",
        lambda a, c: list_result(
            analytics_people.attendance_by_person(
                _conn(c), since=a.since, until=a.until, limit=defaulted(a.limit, 50)
            ),
            ("person_id", "name", "calls", "attended", "absent", "attendance_bp"),
        ),
        args_with(
            (("since", "text", None), ("until", "text", None), ("limit", "int", None)),
            required=("since", "until"),
        ),
    ),
    (
        "sellout",
        "projected sellout for a performance",
        lambda a, c: analytics_boxoffice.sellout_forecast(_conn(c), a.id, as_of=a.as_of),
        args_with((("as_of", "text", None),), ID, required=("id", "as_of")),
    ),
    (
        "budget-forecast",
        "projected final budget for a production",
        lambda a, c: analytics_production.budget_forecast(_conn(c), a.id, as_of=a.as_of),
        args_with((("as_of", "text", None),), ID, required=("id", "as_of")),
    ),
    window_report_leaf(
        "audit",
        "audit activity by actor and entity",
        analytics_operations.audit_by_actor,
        ("actor", "entity", "events", "records_touched", "event_share_bp"),
    ),
    (
        "dashboard",
        "one-screen company snapshot",
        lambda a, c: analytics_operations.company_dashboard(_conn(c), as_of=a.as_of),
        args_with((("as_of", "text", None),), required=("as_of",)),
    ),
    window_report_leaf(
        "weekday-demand",
        "seats sold by performance weekday",
        analytics_boxoffice.weekday_demand,
        ("weekday", "performances", "seats_sold", "revenue_cents", "seats_per_show"),
    ),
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
    as_of_report_leaf(
        "vehicle-fleet",
        "fleet bookings and distance by kind",
        analytics_company.vehicle_fleet,
        ("kind", "vehicles", "bookings", "out_now", "distance_km", "insurance_lapsed"),
    ),
    as_of_report_leaf(
        "media-rights-risk",
        "media assets by rights state",
        lambda conn, as_of: [analytics_company.media_rights_risk(conn, as_of=as_of)],
        ("assets", "cleared", "retired", "lapsed", "expiring_soon", "lapsed_bp"),
    ),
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
)
