"""CLI leaves for finance families."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from promptbook import accounts, donors, finance_reports, grants, invoices, journals
from promptbook.cli_core import (
    actor_call,
    list_result,
    page_handler,
    record_handler,
    show_leaf,
    status_leaf,
    update_leaf,
)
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
    status_leaf("journal entry", journals.STATUSES, journals.set_entry_status),
    (
        "totals",
        "journal entry totals",
        lambda a, c: journals.entry_totals(_conn(c), a.id),
        ID_ARGS,
    ),
)

ENTRY_REPORT_LEAVES: tuple[Leaf, ...] = (
    (
        "reverse",
        "reverse a posted entry",
        record_handler(
            lambda a, c: actor_call(journals.reverse_entry, c, a.id, entry_on=a.entry_on)
        ),
        args_with((("entry_on", "text", None),), ID, required=("id", "entry_on")),
    ),
    plain_report_leaf(
        "trial-balance",
        "trial balance",
        journals.trial_balance,
        ("account_code", "account_name", "debit_cents", "credit_cents", "balance_cents"),
    ),
)

_LINE: tuple[ArgSpec, ...] = (
    ("debit_cents", "text", None),
    ("credit_cents", "text", None),
    NOTES,
)

LINE_LEAVES: tuple[Leaf, ...] = (
    (
        "add",
        "add a journal line",
        record_handler(
            lambda a, c: actor_call(
                journals.create_line, c, a.id, a.account_id, **spec_values(a, _LINE)
            )
        ),
        args_with(
            _LINE,
            ID,
            ("account_id", "int", None),
            required=("id", "account_id"),
        ),
    ),
    show_leaf("show", "journal line", journals.get_line),
    update_leaf("update", "a journal line", _LINE, journals.update_line),
)

_INVOICE: tuple[ArgSpec, ...] = (
    CODE,
    ("customer", "text", None),
    ("amount_cents", "text", None),
    NOTES,
)

INVOICE_LEAVES: tuple[Leaf, ...] = (
    (
        "add",
        "add an invoice",
        record_handler(
            lambda a, c: actor_call(
                invoices.create_invoice,
                c,
                issued_on=a.issued_on,
                due_on=a.due_on,
                production_id=a.production_id,
                **spec_values(a, _INVOICE),
            )
        ),
        args_with(
            _INVOICE,
            ("issued_on", "text", None),
            ("due_on", "text", None),
            ("production_id", "int", None),
            required=("code", "customer", "issued_on", "due_on"),
        ),
    ),
    (
        "list",
        "list invoices",
        page_handler(
            lambda a, c, limit, offset: invoices.list_invoices(
                _conn(c), status=a.status, limit=limit, offset=offset
            ),
            ("id", "code", "customer", "due_on", "amount_cents", "paid_cents", "status"),
        ),
        list_args((("status", "choice", invoices.INVOICE_STATUSES),)),
    ),
    show_leaf("show", "invoice", invoices.get_invoice),
)


def _aged_leaf(help_text: str, report: Callable[..., Any], head: tuple[str, str]) -> Leaf:
    fields = (*head, "due_on", "outstanding_cents", "days_overdue")
    return (
        "aged",
        help_text,
        lambda a, c: list_result(report(_conn(c), as_of=a.as_of), fields),
        args_with((("as_of", "text", None),), required=("as_of",)),
    )


INVOICE_REPORT_LEAVES: tuple[Leaf, ...] = (
    update_leaf("update", "an invoice", _INVOICE, invoices.update_invoice),
    status_leaf("invoice", invoices.INVOICE_STATUSES, invoices.set_invoice_status),
    _aged_leaf("aged debtors", invoices.aged_debtors, ("code", "customer")),
)

_BILL: tuple[ArgSpec, ...] = (
    ("supplier", "text", None),
    ("category", "text", None),
    ("amount_cents", "text", None),
    NOTES,
)

BILL_LEAVES: tuple[Leaf, ...] = (
    (
        "add",
        "add a bill",
        record_handler(
            lambda a, c: actor_call(
                invoices.create_bill,
                c,
                received_on=a.received_on,
                due_on=a.due_on,
                production_id=a.production_id,
                **spec_values(a, _BILL),
            )
        ),
        args_with(
            _BILL,
            ("received_on", "text", None),
            ("due_on", "text", None),
            ("production_id", "int", None),
            required=("supplier", "received_on", "due_on"),
        ),
    ),
    (
        "list",
        "list bills",
        page_handler(
            lambda a, c, limit, offset: invoices.list_bills(
                _conn(c), status=a.status, limit=limit, offset=offset
            ),
            ("id", "supplier", "due_on", "amount_cents", "paid_cents", "status"),
        ),
        list_args((("status", "choice", invoices.BILL_STATUSES),)),
    ),
    show_leaf("show", "bill", invoices.get_bill),
    update_leaf("update", "a bill", _BILL, invoices.update_bill),
    status_leaf("bill", invoices.BILL_STATUSES, invoices.set_bill_status),
)

BILL_REPORT_LEAVES: tuple[Leaf, ...] = (
    _aged_leaf("aged creditors", invoices.aged_creditors, ("supplier", "category")),
)

_PAYMENT: tuple[ArgSpec, ...] = (
    ("amount_cents", "text", None),
    ("method", "choice", invoices.PAYMENT_METHODS),
    ("reference", "text", None),
    NOTES,
)

PAYMENT_LEAVES: tuple[Leaf, ...] = (
    (
        "record",
        "record a payment",
        record_handler(
            lambda a, c: actor_call(
                invoices.record_payment,
                c,
                paid_on=a.paid_on,
                invoice_id=a.invoice_id,
                bill_id=a.bill_id,
                **spec_values(a, _PAYMENT),
            )
        ),
        args_with(
            _PAYMENT,
            ("paid_on", "text", None),
            ("invoice_id", "int", None),
            ("bill_id", "int", None),
            required=("paid_on", "amount_cents"),
        ),
    ),
    show_leaf("show", "payment", invoices.get_payment),
)

_GRANT: tuple[ArgSpec, ...] = (
    CODE,
    ("funder", "text", None),
    ("amount_cents", "text", None),
    ("purpose", "text", None),
    NOTES,
)

GRANT_LEAVES: tuple[Leaf, ...] = (
    (
        "add",
        "add a grant",
        record_handler(
            lambda a, c: actor_call(
                grants.create_grant,
                c,
                production_id=a.production_id,
                restricted=a.restricted == "yes",
                applied_on=a.applied_on,
                **spec_values(a, _GRANT),
            )
        ),
        args_with(
            _GRANT,
            ("production_id", "int", None),
            ("restricted", "choice", ("yes", "no")),
            ("applied_on", "text", None),
            required=("code", "funder"),
        ),
    ),
    (
        "list",
        "list grants",
        page_handler(
            lambda a, c, limit, offset: grants.list_grants(
                _conn(c), status=a.status, limit=limit, offset=offset
            ),
            ("id", "code", "funder", "amount_cents", "received_cents", "status"),
        ),
        list_args((("status", "choice", grants.STATUSES),)),
    ),
    show_leaf("show", "grant", grants.get_grant),
    update_leaf("update", "a grant", _GRANT, grants.update_grant),
    status_leaf("grant", grants.STATUSES, grants.set_grant_status),
)

GRANT_REPORT_LEAVES: tuple[Leaf, ...] = (
    (
        "receive",
        "receive a grant tranche",
        record_handler(
            lambda a, c: actor_call(grants.receive_grant, c, a.id, amount_cents=a.amount_cents)
        ),
        args_with((("amount_cents", "text", None),), ID, required=("id", "amount_cents")),
    ),
    plain_report_leaf(
        "summary",
        "funding summary",
        grants.funding_summary,
        ("restricted", "grants", "awarded_cents", "received_cents", "outstanding_cents"),
    ),
)

_DONOR: tuple[ArgSpec, ...] = (
    NAME,
    ("email", "text", None),
    ("kind", "choice", donors.KINDS),
    NOTES,
)

DONOR_LEAVES: tuple[Leaf, ...] = register_leaves(
    entity="donor",
    specs=_DONOR,
    add_handler=record_handler(
        lambda a, c: actor_call(donors.create_donor, c, **spec_values(a, _DONOR))
    ),
    add_configure=args_with(_DONOR, required=("name",)),
    list_handler=page_handler(
        lambda a, c, limit, offset: donors.list_donors(
            _conn(c),
            active=flag_value(a.active),
            kind=a.kind,
            limit=limit,
            offset=offset,
        ),
        ("id", "name", "email", "kind", "active"),
    ),
    list_configure=active_choice_args("kind", donors.KINDS),
    getter=donors.get_donor,
    updater=donors.update_donor,
    set_active=donors.set_donor_active,
    extra=(
        plain_report_leaf(
            "totals",
            "donor totals",
            donors.donor_totals,
            ("donor_id", "donor_name", "donations", "total_cents"),
        ),
    ),
)

_DONATION: tuple[ArgSpec, ...] = (
    ("amount_cents", "text", None),
    ("method", "choice", donors.METHODS),
    ("campaign", "text", None),
    NOTES,
)

DONATION_LEAVES: tuple[Leaf, ...] = (
    (
        "add",
        "add a donation",
        record_handler(
            lambda a, c: actor_call(
                donors.create_donation,
                c,
                a.donor_id,
                donated_on=a.donated_on,
                production_id=a.production_id,
                **spec_values(a, _DONATION),
            )
        ),
        args_with(
            _DONATION,
            ("donor_id", "int", None),
            ("donated_on", "text", None),
            ("production_id", "int", None),
            required=("donor_id", "donated_on", "amount_cents"),
        ),
    ),
    (
        "list",
        "list donations",
        page_handler(
            lambda a, c, limit, offset: donors.list_donations(
                _conn(c), status=a.status, limit=limit, offset=offset
            ),
            ("id", "donor_id", "donated_on", "amount_cents", "campaign", "status"),
        ),
        list_args((("status", "choice", donors.DONATION_STATUSES),)),
    ),
    show_leaf("show", "donation", donors.get_donation),
    update_leaf("update", "a donation", _DONATION, donors.update_donation),
    status_leaf("donation", donors.DONATION_STATUSES, donors.set_donation_status),
    plain_report_leaf(
        "campaigns",
        "campaign totals",
        donors.campaign_totals,
        ("campaign", "donations", "total_cents"),
    ),
)

REPORT_LEAVES: tuple[Leaf, ...] = (
    (
        "cashflow",
        "cashflow forecast",
        lambda a, c: list_result(
            finance_reports.cashflow_forecast(_conn(c), as_of=a.as_of, weeks=a.weeks or 8),
            ("week_start", "inflow_cents", "outflow_cents", "net_cents"),
        ),
        args_with(
            (("as_of", "text", None), ("weeks", "int", None)),
            required=("as_of",),
        ),
    ),
    (
        "pnl",
        "production profit and loss",
        lambda a, c: finance_reports.production_pnl(_conn(c), a.id),
        ID_ARGS,
    ),
)
