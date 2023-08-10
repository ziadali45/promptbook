"""CLI leaves for bank reconciliation."""

from __future__ import annotations

from promptbook import bank
from promptbook.cli_core import actor_call, list_result, page_handler, record_handler
from promptbook.cli_core import require_conn as _conn
from promptbook.cli_register import child_leaves, register_leaves
from promptbook.cli_specs import (
    CODE,
    ID,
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
    ("bank_name", "text", None),
    ("account_ref", "text", None),
    ("kind", "choice", bank.ACCOUNT_KINDS),
    ("opening_cents", "text", None),
    NOTES,
)

BANK_ACCOUNT_LEAVES: tuple[Leaf, ...] = register_leaves(
    entity="bank account",
    specs=_ACCOUNT,
    add_handler=record_handler(
        lambda a, c: actor_call(bank.create_bank_account, c, **spec_values(a, _ACCOUNT))
    ),
    add_configure=args_with(_ACCOUNT, required=("code", "name")),
    list_handler=page_handler(
        lambda a, c, limit, offset: bank.list_bank_accounts(
            _conn(c),
            active=flag_value(a.active),
            kind=a.kind,
            limit=limit,
            offset=offset,
        ),
        ("id", "code", "name", "kind", "opening_cents", "active"),
    ),
    list_configure=active_choice_args("kind", bank.ACCOUNT_KINDS),
    getter=bank.get_bank_account,
    updater=bank.update_bank_account,
    set_active=bank.set_bank_account_active,
)


_STATEMENT: tuple[ArgSpec, ...] = (
    ("opening_cents", "text", None),
    ("closing_cents", "text", None),
    NOTES,
)

BANK_STATEMENT_LEAVES: tuple[Leaf, ...] = child_leaves(
    entity="bank statement",
    specs=_STATEMENT,
    creator=bank.create_statement,
    lister=bank.list_statements,
    getter=bank.get_statement,
    updater=bank.update_statement,
    statuses=bank.STATEMENT_STATUSES,
    setter=bank.set_statement_status,
    list_fields=("id", "period_start", "period_end", "closing_cents", "status"),
    add_specs=(("period_start", "text", None), ("period_end", "text", None)),
    add_required=("period_start", "period_end"),
    extra=(
        (
            "summary",
            "statement reconciliation summary",
            lambda a, c: bank.statement_summary(_conn(c), a.id),
            args_with((ID,), required=("id",)),
        ),
    ),
)
