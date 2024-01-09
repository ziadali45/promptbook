"""CLI leaves for cross-production analytics reports."""

from __future__ import annotations

from promptbook import (
    analytics_production,
    analytics_sales,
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
)
