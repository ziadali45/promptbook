"""CLI leaves for roles and castings."""

from __future__ import annotations

from promptbook import castings, roles
from promptbook.cli_core import (
    active_leaf,
    actor_call,
    page_handler,
    record_handler,
    show_leaf,
)
from promptbook.cli_core import require_conn as _conn
from promptbook.cli_register import child_leaves, id_report_leaf, status_leaf
from promptbook.cli_specs import (
    NAME,
    NOTES,
    ArgSpec,
    Leaf,
    args_with,
    id_choice_args,
    spec_values,
)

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

CASTING_LEAVES: tuple[Leaf, ...] = (
    (
        "offer",
        "offer a role to a person",
        record_handler(
            lambda a, c: actor_call(
                castings.create_casting,
                c,
                a.role_id,
                a.person_id,
                **spec_values(a, _CASTING),
            )
        ),
        args_with(
            _CASTING,
            ("role_id", "int", None),
            ("person_id", "int", None),
            required=("role_id", "person_id"),
        ),
    ),
    (
        "list",
        "list castings for a role",
        page_handler(
            lambda a, c, limit, offset: castings.list_castings(
                _conn(c), a.id, status=a.status, limit=limit, offset=offset
            ),
            ("id", "role_id", "person_id", "status", "is_cover", "fee_cents"),
        ),
        id_choice_args("status", castings.STATUSES),
    ),
    show_leaf("show", "casting", castings.get_casting),
    status_leaf("casting", castings.set_casting_status, castings.STATUSES),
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
