"""CLI leaves for audience families."""

from __future__ import annotations

from promptbook import audience
from promptbook.cli_core import actor_call, list_result, page_handler, record_handler
from promptbook.cli_core import require_conn as _conn
from promptbook.cli_register import child_leaves, register_leaves
from promptbook.cli_specs import (
    CODE,
    NAME,
    NOTES,
    ArgSpec,
    Leaf,
    active_choice_args,
    args_with,
    flag_value,
    spec_values,
)

_PATRON: tuple[ArgSpec, ...] = (
    CODE,
    NAME,
    ("email", "text", None),
    ("phone", "text", None),
    ("kind", "choice", audience.PATRON_KINDS),
    ("consent_email", "flag", None),
    ("consent_post", "flag", None),
    NOTES,
)


PATRON_LEAVES: tuple[Leaf, ...] = register_leaves(
    entity="patron",
    specs=_PATRON,
    add_handler=record_handler(
        lambda a, c: actor_call(audience.create_patron, c, **spec_values(a, _PATRON))
    ),
    add_configure=args_with(_PATRON, required=("code", "name")),
    list_handler=page_handler(
        lambda a, c, limit, offset: audience.list_patrons(
            _conn(c),
            active=flag_value(a.active),
            kind=a.kind,
            limit=limit,
            offset=offset,
        ),
        ("id", "code", "name", "kind", "consent_email", "active"),
    ),
    list_configure=active_choice_args("kind", audience.PATRON_KINDS),
    getter=audience.get_patron,
    updater=audience.update_patron,
    set_active=audience.set_patron_active,
    extra=(
        (
            "mailing",
            "consented mailing list for a channel",
            lambda a, c: list_result(
                audience.mailing_list(_conn(c), channel=a.channel),
                ("patron_id", "code", "name", "email", "phone"),
            ),
            args_with(
                (("channel", "choice", ("email", "post")),), required=("channel",)
            ),
        ),
    ),
)
