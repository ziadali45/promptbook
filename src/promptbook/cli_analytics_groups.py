"""Grouped analytics CLI leaves, split from depth leaves."""

from __future__ import annotations

from promptbook import (
    analytics_audience,
    analytics_company,
    analytics_finance,
    analytics_inventory,
    analytics_marketing,
    analytics_people,
    analytics_production,
    analytics_sales,
    analytics_touring,
)
from promptbook.cli_report_leaves import (
    as_of_report_leaf,
    plain_report_leaf,
    window_report_leaf,
)
from promptbook.cli_specs import Leaf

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
