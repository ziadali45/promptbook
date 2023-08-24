"""CLI leaves for performances and ticketing."""

from __future__ import annotations

from promptbook import performances, ticketing
from promptbook.cli_core import (
    actor_call,
    page_handler,
    record_handler,
)
from promptbook.cli_core import require_conn as _conn
from promptbook.cli_register import (
    child_leaves,
    id_report_leaf,
    status_leaf,
    window_report_leaf,
)
from promptbook.cli_specs import (
    ID,
    NOTES,
    ArgSpec,
    Leaf,
    args_with,
    id_choice_args,
    id_paging,
)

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
)

TICKET_LEAVES: tuple[Leaf, ...] = (
    (
        "add-type",
        "add a ticket type to a performance",
        record_handler(
            lambda a, c: actor_call(
                ticketing.create_ticket_type,
                c,
                a.id,
                code=a.code,
                name=a.name,
                price_cents=a.price_cents,
                allocation=a.allocation,
            )
        ),
        args_with(
            (
                ("code", "text", None),
                ("name", "text", None),
                ("price_cents", "text", None),
                ("allocation", "int", None),
            ),
            ID,
            required=("id", "code", "name"),
        ),
    ),
    (
        "types",
        "list ticket types for a performance",
        page_handler(
            lambda a, c, limit, offset: ticketing.list_ticket_types(
                _conn(c), a.id, limit=limit, offset=offset
            ),
            ("id", "code", "name", "price_cents", "allocation", "active"),
        ),
        id_paging,
    ),
    (
        "sell",
        "sell tickets",
        record_handler(
            lambda a, c: actor_call(
                ticketing.sell_tickets,
                c,
                a.id,
                a.ticket_type_id,
                sold_on=a.sold_on,
                quantity=a.quantity,
                channel=a.channel,
                buyer_name=a.buyer_name,
                buyer_email=a.buyer_email,
                notes=a.notes,
            )
        ),
        args_with(
            (
                ("ticket_type_id", "int", None),
                ("sold_on", "text", None),
                ("quantity", "int", None),
                ("channel", "choice", ticketing.CHANNELS),
                ("buyer_name", "text", None),
                ("buyer_email", "text", None),
                NOTES,
            ),
            ID,
            required=("id", "ticket_type_id", "sold_on"),
        ),
    ),
)

TICKET_REPORT_LEAVES: tuple[Leaf, ...] = (
    (
        "sales",
        "list ticket sales for a performance",
        page_handler(
            lambda a, c, limit, offset: ticketing.list_sales(
                _conn(c), a.id, status=a.status, limit=limit, offset=offset
            ),
            (
                "id",
                "ticket_type_id",
                "quantity",
                "total_cents",
                "channel",
                "status",
                "sold_on",
            ),
        ),
        id_choice_args("status", ticketing.SALE_STATUSES),
    ),
    status_leaf(
        "ticket sale",
        ticketing.set_sale_status,
        ticketing.SALE_STATUSES,
        name="sale-status",
    ),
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
