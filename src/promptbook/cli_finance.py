"""CLI leaves for finance families."""

from __future__ import annotations

from promptbook import accounts
from promptbook.cli_core import actor_call, page_handler, record_handler
from promptbook.cli_core import require_conn as _conn
from promptbook.cli_register import plain_report_leaf, register_leaves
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

_ACCOUNT: tuple[ArgSpec, ...] = (
    CODE,
    NAME,
    ("kind", "choice", accounts.KINDS),
    NOTES,
)

ACCOUNT_LEAVES: tuple[Leaf, ...] = register_leaves(
    entity="account",
    specs=_ACCOUNT,
    add_handler=record_handler(
        lambda a, c: actor_call(accounts.create_account, c, **spec_values(a, _ACCOUNT))
    ),
    add_configure=args_with(_ACCOUNT, required=("code", "name")),
    list_handler=page_handler(
        lambda a, c, limit, offset: accounts.list_accounts(
            _conn(c),
            active=flag_value(a.active),
            kind=a.kind,
            limit=limit,
            offset=offset,
        ),
        ("id", "code", "name", "kind", "active"),
    ),
    list_configure=active_choice_args("kind", accounts.KINDS),
    getter=accounts.get_account,
    updater=accounts.update_account,
    set_active=accounts.set_account_active,
    extra=(
        plain_report_leaf(
            "summary", "accounts by kind", accounts.kind_summary, ("kind", "accounts")
        ),
    ),
)
