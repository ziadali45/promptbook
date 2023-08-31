"""CLI leaves for roles and castings."""

from __future__ import annotations

from promptbook import castings, roles
from promptbook.cli_core import active_leaf
from promptbook.cli_register import child_leaves, id_report_leaf
from promptbook.cli_specs import NAME, NOTES, ArgSpec, Leaf

_ROLE: tuple[ArgSpec, ...] = (
    ("code", "text", None),
    NAME,
    ("kind", "choice", roles.KINDS),
    ("billing_order", "int", None),
    ("description", "text", None),
    NOTES,
)

ROLE_LEAVES: tuple[Leaf, ...] = child_leaves(
    entity="role",
    specs=_ROLE,
    creator=roles.create_role,
    lister=roles.list_roles,
    getter=roles.get_role,
    updater=roles.update_role,
    statuses=(),
    setter=None,
    list_fields=("id", "code", "name", "kind", "billing_order", "active"),
    add_required=("code", "name"),
    extra=(
        active_leaf("set-active", "a role", roles.set_role_active),
        id_report_leaf(
            "summary", "role summary by kind", roles.role_summary, ("kind", "roles")
        ),
    ),
)

_CASTING: tuple[ArgSpec, ...] = (
    ("is_cover", "flag", None),
    ("fee_cents", "text", None),
    NOTES,
)

CASTING_LEAVES: tuple[Leaf, ...] = child_leaves(
    entity="casting",
    specs=_CASTING,
    creator=castings.create_casting,
    lister=castings.list_castings,
    getter=castings.get_casting,
    updater=castings.update_casting,
    statuses=castings.STATUSES,
    setter=castings.set_casting_status,
    list_fields=("id", "role_id", "person_id", "status", "is_cover", "fee_cents"),
    add_specs=(("person_id", "int", None),),
    add_required=("person_id",),
    add_name="offer",
    parent_field="role_id",
)

CASTING_REPORT_LEAVES: tuple[Leaf, ...] = (
    id_report_leaf(
        "board",
        "casting board for a production",
        castings.casting_board,
        (
            "role_id",
            "role_code",
            "role_name",
            "kind",
            "billing_order",
            "casting_id",
            "person_code",
            "person_name",
            "is_cover",
            "fee_cents",
        ),
    ),
    id_report_leaf(
        "uncast",
        "roles without an accepted casting",
        castings.uncast_roles,
        ("role_id", "code", "name", "kind", "billing_order"),
    ),
    id_report_leaf(
        "commitments",
        "castings held by a person",
        castings.person_commitments,
        (
            "casting_id",
            "status",
            "is_cover",
            "role_code",
            "production_code",
            "production_status",
        ),
    ),
    id_report_leaf(
        "summary",
        "casting summary by status",
        castings.casting_summary,
        ("status", "castings", "fee_cents"),
    ),
)
