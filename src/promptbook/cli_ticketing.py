"""CLI leaves for performances and ticketing."""

from __future__ import annotations

from promptbook import performances, ticketing
from promptbook.cli_register import child_leaves
from promptbook.cli_report_leaves import id_report_leaf, plain_report_leaf, window_report_leaf
from promptbook.cli_specs import NOTES, ArgSpec, Leaf

_PERFORMANCE: tuple[ArgSpec, ...] = (
    ("running_minutes", "int", None),
    ("interval_minutes", "int", None),
    ("capacity", "int", None),
    NOTES,
)

PERFORMANCE_LEAVES: tuple[Leaf, ...] = child_leaves(
    entity="performance",
    specs=_PERFORMANCE,
    creator=performances.schedule_performance,
    lister=performances.list_performances,
    getter=performances.get_performance,
    updater=performances.update_performance,
    statuses=performances.STATUSES,
    setter=performances.set_performance_status,
    list_fields=("id", "venue_id", "performance_on", "starts_at", "status", "capacity"),
    add_specs=(
        ("venue_id", "int", None),
        ("performance_on", "text", None),
        ("starts_at", "text", None),
        ("doors_at", "text", None),
    ),
    add_required=("venue_id", "performance_on", "starts_at"),
    add_name="schedule",
)

PERFORMANCE_REPORT_LEAVES: tuple[Leaf, ...] = (
    window_report_leaf(
        "between",
        "performances in a window",
        performances.performances_between,
        (
            "performance_id",
            "production_code",
            "venue_code",
            "performance_on",
            "starts_at",
            "status",
            "capacity",
        ),
    ),
    plain_report_leaf(
        "venue-load",
        "performances and seats per venue month",
        performances.venue_load_by_month,
        ("venue_code", "month", "performances", "completed", "cancelled", "seats_offered"),
    ),
)

_TICKET_TYPE: tuple[ArgSpec, ...] = (
    ("code", "text", None),
    ("name", "text", None),
    ("price_cents", "text", None),
    ("allocation", "int", None),
)

_SALE: tuple[ArgSpec, ...] = (
    ("buyer_name", "text", None),
    ("buyer_email", "text", None),
    NOTES,
)

TICKET_LEAVES: tuple[Leaf, ...] = child_leaves(
    entity="ticket type",
    specs=_TICKET_TYPE,
    creator=ticketing.create_ticket_type,
    lister=ticketing.list_ticket_types,
    getter=ticketing.get_ticket_type,
    updater=ticketing.update_ticket_type,
    list_fields=("id", "code", "name", "price_cents", "allocation", "active"),
    add_required=("code", "name"),
    add_name="add-type",
    list_name="types",
    show_name="type-show",
    update_name="type-update",
) + child_leaves(
    entity="ticket sale",
    specs=_SALE,
    creator=ticketing.sell_tickets,
    lister=ticketing.list_sales,
    getter=ticketing.get_sale,
    updater=ticketing.update_sale,
    statuses=ticketing.SALE_STATUSES,
    setter=ticketing.set_sale_status,
    list_fields=(
        "id",
        "ticket_type_id",
        "quantity",
        "total_cents",
        "channel",
        "status",
        "sold_on",
    ),
    add_specs=(
        ("ticket_type_id", "int", None),
        ("sold_on", "text", None),
        ("quantity", "int", None),
        ("channel", "choice", ticketing.CHANNELS),
    ),
    add_required=("ticket_type_id", "sold_on"),
    add_name="sell",
    list_name="sales",
    show_name="sale-show",
    update_name="sale-update",
    status_name="sale-status",
)

TICKET_REPORT_LEAVES: tuple[Leaf, ...] = (
    id_report_leaf(
        "box-office",
        "box office summary for a performance",
        ticketing.box_office_summary,
        ("status", "channel", "tickets", "total_cents"),
    ),
    id_report_leaf(
        "by-type",
        "sales by ticket type",
        ticketing.sales_by_type,
        (
            "ticket_type_id",
            "code",
            "name",
            "price_cents",
            "allocation",
            "sold",
            "total_cents",
            "capacity",
            "remaining",
        ),
    ),
)
