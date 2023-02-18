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
