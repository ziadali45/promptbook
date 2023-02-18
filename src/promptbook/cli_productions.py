"""CLI leaves for productions, people, and rehearsals."""

from __future__ import annotations

from typing import Any

from promptbook import people, productions, rehearsals
from promptbook.cli_core import (
    ACTIVE,
    CODE,
    ID,
    NAME,
    NOTES,
    WINDOW_ARGS,
    ArgSpec,
    Leaf,
    active_leaf,
    actor_call,
    args_with,
    flag_value,
    id_paging,
    list_args,
    list_result,
    page_handler,
    record_handler,
    show_leaf,
    spec_values,
    update_leaf,
)
from promptbook.cli_core import require_conn as _conn

_PRODUCTION: tuple[ArgSpec, ...] = (
    CODE,
    ("title", "text", None),
    ("playwright", "text", None),
    NOTES,
)


def _production_list_args(parser: Any) -> None:
    list_args((ACTIVE,))(parser)
    parser.add_argument("--status", choices=productions.STATUSES)


_production_list = page_handler(
    lambda a, c, limit, offset: productions.list_productions(
        _conn(c),
        active=flag_value(a.active),
        status=a.status,
        limit=limit,
        offset=offset,
    ),
    ("id", "code", "title", "status", "opens_on", "closes_on", "active"),
)

PRODUCTION_LEAVES: tuple[Leaf, ...] = (
    (
        "add",
        "add a production",
        record_handler(
            lambda a, c: actor_call(
                productions.create_production,
                c,
                opens_on=a.opens_on,
                closes_on=a.closes_on,
                **spec_values(a, _PRODUCTION),
            )
        ),
        args_with(
            (*_PRODUCTION, ("opens_on", "text", None), ("closes_on", "text", None)),
            required=("code", "title"),
        ),
    ),
    ("list", "list productions", _production_list, _production_list_args),
    show_leaf("show", "production", productions.get_production),
    update_leaf("update", "a production", _PRODUCTION, productions.update_production),
    active_leaf("set-active", "a production", productions.set_production_active),
    (
        "status",
        "set production status",
        record_handler(
            lambda a, c: actor_call(
                productions.set_production_status, c, a.id, status=a.status
            )
        ),
        args_with(
            (("status", "choice", productions.STATUSES),),
            ID,
            required=("id", "status"),
        ),
    ),
    (
        "opening",
        "productions opening in a window",
        lambda a, c: list_result(
            productions.opening_between(_conn(c), since=a.since, until=a.until),
            ("production_id", "code", "title", "status", "opens_on", "closes_on"),
        ),
        WINDOW_ARGS,
    ),
    (
        "summary",
        "production summary by status",
        lambda a, c: list_result(
            productions.status_summary(_conn(c)), ("status", "productions")
        ),
        args_with(()),
    ),
)
