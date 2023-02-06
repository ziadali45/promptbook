"""CLI leaves for roles and castings."""

from __future__ import annotations

from promptbook import castings, roles
from promptbook.cli_core import (
    ID,
    NAME,
    NOTES,
    ArgSpec,
    Leaf,
    active_leaf,
    actor_call,
    args_with,
    id_paging,
    list_result,
    page_handler,
    record_handler,
    show_leaf,
    spec_values,
    update_leaf,
)
from promptbook.cli_core import require_conn as _conn

_ROLE: tuple[ArgSpec, ...] = (
    ("code", "text", None),
    NAME,
    ("kind", "choice", roles.KINDS),
    ("billing_order", "int", None),
    ("description", "text", None),
    NOTES,
)

ROLE_LEAVES: tuple[Leaf, ...] = (
