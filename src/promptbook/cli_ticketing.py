"""CLI leaves for performances and ticketing."""

from __future__ import annotations

from promptbook import performances, ticketing
from promptbook.cli_core import (
    NOTES,
    actor_call,
    list_result,
    page_handler,
    record_handler,
    show_leaf,
)
from promptbook.cli_core import require_conn as _conn
from promptbook.cli_specs import (
    ID,
    WINDOW_ARGS,
    ArgSpec,
    Leaf,
    args_with,
    id_paging,
)

_PERFORMANCE: tuple[ArgSpec, ...] = (
    ("venue_id", "int", None),
    ("performance_on", "text", None),
    ("starts_at", "text", None),
    ("doors_at", "text", None),
    ("running_minutes", "int", None),
    ("interval_minutes", "int", None),
    ("capacity", "int", None),
    NOTES,
)

PERFORMANCE_LEAVES: tuple[Leaf, ...] = (
    (
        "schedule",
        "schedule a performance",
        record_handler(
            lambda a, c: actor_call(
                performances.schedule_performance,
                c,
                a.id,
                a.venue_id,
                performance_on=a.performance_on,
                starts_at=a.starts_at,
                doors_at=a.doors_at,
                running_minutes=a.running_minutes,
                interval_minutes=a.interval_minutes,
                capacity=a.capacity,
                notes=a.notes,
            )
        ),
        args_with(
            _PERFORMANCE,
            ID,
            required=("id", "venue_id", "performance_on", "starts_at"),
        ),
    ),
)

PERFORMANCE_REPORT_LEAVES: tuple[Leaf, ...] = (
    (
        "list",
        "list production performances",
        page_handler(
            lambda a, c, limit, offset: performances.list_performances(
                _conn(c), a.id, status=a.status, limit=limit, offset=offset
            ),
            (
                "id",
                "venue_id",
                "performance_on",
                "starts_at",
                "status",
                "capacity",
            ),
        ),
        lambda parser: (
            id_paging(parser),
            parser.add_argument("--status", choices=performances.STATUSES),
        ),
    ),
    show_leaf("show", "performance", performances.get_performance),
    (
        "status",
        "set performance status",
        record_handler(
            lambda a, c: actor_call(
                performances.set_performance_status, c, a.id, status=a.status
            )
        ),
        args_with(
            (("status", "choice", performances.STATUSES),),
            ID,
            required=("id", "status"),
        ),
    ),
    (
        "between",
        "performances in a window",
        lambda a, c: list_result(
            performances.performances_between(
                _conn(c), since=a.since, until=a.until
            ),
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
        WINDOW_ARGS,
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
        lambda parser: (
            id_paging(parser),
            parser.add_argument("--status", choices=ticketing.SALE_STATUSES),
        ),
    ),
    (
        "sale-status",
        "set ticket sale status",
        record_handler(
            lambda a, c: actor_call(
                ticketing.set_sale_status, c, a.id, status=a.status
            )
        ),
        args_with(
            (("status", "choice", ticketing.SALE_STATUSES),),
            ID,
            required=("id", "status"),
        ),
    ),
    (
        "box-office",
        "box office summary for a performance",
        lambda a, c: list_result(
            ticketing.box_office_summary(_conn(c), a.id),
            ("status", "channel", "tickets", "total_cents"),
        ),
        args_with((ID,), required=("id",)),
    ),
    (
        "by-type",
        "sales by ticket type",
        lambda a, c: list_result(
            ticketing.sales_by_type(_conn(c), a.id),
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
        args_with((ID,), required=("id",)),
    ),
)
