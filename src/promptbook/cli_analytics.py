"""CLI leaves for cross-production analytics reports."""

from __future__ import annotations

from promptbook import (
    analytics_audience,
    analytics_finance,
    analytics_people,
    analytics_production,
    analytics_sales,
    analytics_technical,
)
from promptbook.cli_register import as_of_report_leaf, plain_report_leaf, window_report_leaf
from promptbook.cli_specs import Leaf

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
)
