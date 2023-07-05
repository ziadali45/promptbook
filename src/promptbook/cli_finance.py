"""CLI leaves for finance families."""

from __future__ import annotations

from promptbook import accounts, journals
from promptbook.cli_core import actor_call, page_handler, record_handler, show_leaf, update_leaf
from promptbook.cli_core import require_conn as _conn
from promptbook.cli_register import plain_report_leaf, register_leaves
from promptbook.cli_specs import (
    CODE,
    ID,
    ID_ARGS,
    NAME,
    NOTES,
    ArgSpec,
    Leaf,
    active_choice_args,
    args_with,
    flag_value,
    list_args,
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

_ENTRY: tuple[ArgSpec, ...] = (("memo", "text", None), NOTES)

ENTRY_LEAVES: tuple[Leaf, ...] = (
    (
        "add",
        "add a journal entry",
        record_handler(
            lambda a, c: actor_call(
                journals.create_entry,
                c,
                entry_on=a.entry_on,
                production_id=a.production_id,
                **spec_values(a, _ENTRY),
            )
        ),
        args_with(
            _ENTRY,
            ("entry_on", "text", None),
            ("production_id", "int", None),
            required=("entry_on",),
        ),
    ),
    (
        "list",
        "list journal entries",
        page_handler(
            lambda a, c, limit, offset: journals.list_entries(
                _conn(c), status=a.status, limit=limit, offset=offset
            ),
            ("id", "entry_on", "memo", "production_id", "status"),
        ),
        list_args((("status", "choice", journals.STATUSES),)),
    ),
    show_leaf("show", "journal entry", journals.get_entry),
    update_leaf("update", "a journal entry", _ENTRY, journals.update_entry),
    (
        "status",
        "set journal entry status",
        record_handler(
            lambda a, c: actor_call(journals.set_entry_status, c, a.id, status=a.status)
        ),
        args_with(
            (("status", "choice", journals.STATUSES),),
            ID,
            required=("id", "status"),
        ),
    ),
    (
        "totals",
        "journal entry totals",
        lambda a, c: journals.entry_totals(_conn(c), a.id),
        ID_ARGS,
    ),
)
