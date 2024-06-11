"""Permission CLI leaves."""

from __future__ import annotations

from promptbook import permissions
from promptbook.cli_core import list_result
from promptbook.cli_core import require_conn as _conn
from promptbook.cli_register import register_family_leaves
from promptbook.cli_report_leaves import plain_report_leaf
from promptbook.cli_specs import NOTES, ArgSpec, Leaf, args_with

_ROLE: tuple[ArgSpec, ...] = (
    ("role", "choice", permissions.ROLES),
    NOTES,
)

ACTOR_ROLE_LEAVES: tuple[Leaf, ...] = register_family_leaves(
    entity="actor role",
    specs=_ROLE,
    creator=permissions.grant_role,
    lister=permissions.list_actor_roles,
    getter=permissions.get_actor_role,
    updater=permissions.update_actor_role,
    set_active=permissions.set_actor_role_active,
    list_fields=("id", "actor", "role", "granted_by", "active"),
    add_specs=(("subject", "text", None),),
    add_required=("subject", "role"),
    extra=(
        plain_report_leaf(
            "holders",
            "active role holders",
            permissions.role_holders,
            ("role", "holders", "actors"),
        ),
        (
            "for-actor",
            "roles held by an actor",
            lambda a, c: list_result(
                [{"role": role} for role in permissions.roles_for(_conn(c), a.actor)],
                ("role",),
            ),
            args_with((("actor", "text", None),), required=("actor",)),
        ),
    ),
)
