"""CLI leaves for roles and castings."""

from __future__ import annotations

from promptbook import castings, roles
from promptbook.cli_core import (
    active_leaf,
    actor_call,
    list_result,
    page_handler,
    record_handler,
    show_leaf,
    update_leaf,
)
from promptbook.cli_specs import (
    ID,
    NAME,
    NOTES,
    ArgSpec,
    Leaf,
    args_with,
    id_paging,
    spec_values,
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
        lambda parser: (
            id_paging(parser),
            parser.add_argument("--status", choices=castings.STATUSES),
        ),
    ),
    show_leaf("show", "casting", castings.get_casting),
    (
        "status",
        "set casting status",
        record_handler(
            lambda a, c: actor_call(
                castings.set_casting_status, c, a.id, status=a.status
            )
        ),
        args_with(
            (("status", "choice", castings.STATUSES),),
            ID,
            required=("id", "status"),
        ),
    ),
)

CASTING_REPORT_LEAVES: tuple[Leaf, ...] = (
    (
        "board",
        "casting board for a production",
        lambda a, c: list_result(
            castings.casting_board(_conn(c), a.id),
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
        args_with((ID,), required=("id",)),
    ),
    (
        "uncast",
        "roles without an accepted casting",
        lambda a, c: list_result(
            castings.uncast_roles(_conn(c), a.id),
            ("role_id", "code", "name", "kind", "billing_order"),
        ),
        args_with((ID,), required=("id",)),
    ),
    (
        "commitments",
        "castings held by a person",
        lambda a, c: list_result(
            castings.person_commitments(_conn(c), a.id),
            (
                "casting_id",
                "status",
                "is_cover",
                "role_code",
                "production_code",
                "production_status",
            ),
        ),
        args_with((ID,), required=("id",)),
    ),
    (
        "summary",
        "casting summary by status",
        lambda a, c: list_result(
            castings.casting_summary(_conn(c), a.id),
            ("status", "castings", "fee_cents"),
        ),
        args_with((ID,), required=("id",)),
    ),
)
