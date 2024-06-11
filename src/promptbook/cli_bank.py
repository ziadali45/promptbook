"""CLI leaves for bank reconciliation."""

from __future__ import annotations

from promptbook import bank, bank_lines
from promptbook.cli_core import actor_call, record_handler
from promptbook.cli_core import require_conn as _conn
from promptbook.cli_register import child_leaves, register_family_leaves
from promptbook.cli_report_leaves import as_of_report_leaf
from promptbook.cli_specs import CODE, ID, NAME, NOTES, ArgSpec, Leaf, args_with

_ACCOUNT: tuple[ArgSpec, ...] = (
    CODE,
    NAME,
    ("bank_name", "text", None),
    ("account_ref", "text", None),
    ("kind", "choice", bank.ACCOUNT_KINDS),
    ("opening_cents", "text", None),
    NOTES,
)

BANK_ACCOUNT_LEAVES: tuple[Leaf, ...] = register_family_leaves(
    entity="bank account",
    specs=_ACCOUNT,
    creator=bank.create_bank_account,
    lister=bank.list_bank_accounts,
    getter=bank.get_bank_account,
    updater=bank.update_bank_account,
    set_active=bank.set_bank_account_active,
    list_fields=("id", "code", "name", "kind", "opening_cents", "active"),
    add_required=("code", "name"),
    choice_field="kind",
    choice_values=bank.ACCOUNT_KINDS,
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


_LINE: tuple[ArgSpec, ...] = (
    ("description", "text", None),
    ("amount_cents", "text", None),
    ("reference", "text", None),
    NOTES,
)

BANK_LINE_LEAVES: tuple[Leaf, ...] = child_leaves(
    entity="bank line",
    specs=_LINE,
    creator=bank_lines.create_bank_line,
    lister=bank_lines.list_bank_lines,
    getter=bank_lines.get_bank_line,
    updater=bank_lines.update_bank_line,
    statuses=bank_lines.LINE_STATUSES,
    setter=bank_lines.set_bank_line_status,
    list_fields=("id", "line_on", "description", "amount_cents", "status", "matched_kind"),
    add_specs=(("line_on", "text", None),),
    add_required=("line_on", "description", "amount_cents"),
    extra=(
        (
            "match",
            "match a bank line to a record",
            record_handler(
                lambda a, c: actor_call(
                    bank_lines.match_bank_line,
                    c,
                    a.id,
                    matched_kind=a.matched_kind,
                    matched_id=a.matched_id,
                )
            ),
            args_with(
                (("matched_kind", "choice", bank_lines.MATCH_KINDS), ("matched_id", "int", None)),
                ID,
                required=("id", "matched_kind"),
            ),
        ),
        as_of_report_leaf(
            "unmatched",
            "unmatched bank lines by age",
            bank_lines.unmatched_lines,
            ("line_id", "line_on", "description", "amount_cents", "days_waiting"),
        ),
    ),
)
