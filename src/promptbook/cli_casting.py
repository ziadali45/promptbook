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
    (
        "add",
        "add a role to a production",
        record_handler(
            lambda a, c: actor_call(
                roles.create_role, c, a.id, **spec_values(a, _ROLE)
            )
        ),
        args_with(_ROLE, ID, required=("id", "code", "name")),
    ),
    (
        "list",
        "list production roles",
        page_handler(
            lambda a, c, limit, offset: roles.list_roles(
                _conn(c), a.id, limit=limit, offset=offset
            ),
            ("id", "code", "name", "kind", "billing_order", "active"),
        ),
        id_paging,
    ),
    show_leaf("show", "role", roles.get_role),
    update_leaf("update", "a role", _ROLE, roles.update_role),
    active_leaf("set-active", "a role", roles.set_role_active),
    (
        "summary",
        "role summary by kind",
        lambda a, c: list_result(
            roles.role_summary(_conn(c), a.id), ("kind", "roles")
        ),
        args_with((ID,), required=("id",)),
    ),
)
