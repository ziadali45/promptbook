"""CLI leaves for core depth: waitlist, transfers, credits."""

from __future__ import annotations

from promptbook import budget_transfers, credit_notes, period_closes, waitlist
from promptbook.cli_core import actor_call, page_handler, record_handler
from promptbook.cli_specs import ID_ARGS, Leaf, args_with

_PERF = ("performance_id", "int", None)
WAITLIST_LEAVES: tuple[Leaf, ...] = (
    (
        "waitlist-join",
        "join a performance waitlist",
        record_handler(
            lambda a, c: actor_call(
                waitlist.join_waitlist,
                c,
                a.performance_id,
                buyer_email=a.buyer_email,
                buyer_name=a.buyer_name or "",
                quantity=a.quantity or 1,
                joined_on=a.joined_on,
            )
        ),
        args_with(
            (
                _PERF,
                ("buyer_email", "text", None),
                ("buyer_name", "text", None),
                ("quantity", "int", None),
                ("joined_on", "text", None),
            ),
            required=("performance_id", "buyer_email", "joined_on"),
        ),
    ),
    (
        "waitlist-list",
        "list a performance waitlist",
        page_handler(
            lambda a, c, limit, offset: waitlist.list_waitlist(
                c, a.performance_id, limit=limit, offset=offset
            ),
            ("id", "buyer_email", "quantity", "status", "joined_on"),
        ),
        args_with(
            (_PERF, ("limit", "int", None), ("offset", "int", None)),
            required=("performance_id",),
        ),
    ),
    (
        "waitlist-offer",
        "offer seats to the longest-waiting buyer",
        record_handler(
            lambda a, c: actor_call(
                waitlist.offer_next_waitlist, c, a.performance_id, offered_on=a.offered_on
            )
        ),
        args_with((_PERF, ("offered_on", "text", None)), required=("performance_id", "offered_on")),
    ),
    (
        "waitlist-leave",
        "remove a buyer from the waitlist",
        record_handler(lambda a, c: actor_call(waitlist.leave_waitlist, c, a.id)),
        ID_ARGS,
    ),
)

BUDGET_TRANSFER_LEAVES: tuple[Leaf, ...] = (
    (
        "transfer",
        "move planned budget between lines",
        record_handler(
            lambda a, c: actor_call(
                budget_transfers.transfer_budget,
                c,
                a.from_line_id,
                a.to_line_id,
                amount_cents=a.amount_cents,
                transferred_on=a.transferred_on,
                reason=a.reason or "",
            )
        ),
        args_with(
            (
                ("from_line_id", "int", None),
                ("to_line_id", "int", None),
                ("amount_cents", "int", None),
                ("transferred_on", "text", None),
                ("reason", "text", None),
            ),
            required=("from_line_id", "to_line_id", "amount_cents", "transferred_on"),
        ),
    ),
)

CREDIT_LEAVES: tuple[Leaf, ...] = (
    (
        "credit-note",
        "issue a credit note against an invoice",
        record_handler(
            lambda a, c: actor_call(
                credit_notes.issue_credit_note,
                c,
                a.invoice_id,
                amount_cents=a.amount_cents,
                issued_on=a.issued_on,
                reason=a.reason or "",
            )
        ),
        args_with(
            (
                ("invoice_id", "int", None),
                ("amount_cents", "int", None),
                ("issued_on", "text", None),
                ("reason", "text", None),
            ),
            required=("invoice_id", "amount_cents", "issued_on"),
        ),
    ),
)

PERIOD_LEAVES: tuple[Leaf, ...] = (
    (
        "close-period",
        "close a ledger month",
        record_handler(
            lambda a, c: actor_call(
                period_closes.close_period, c, period=a.period, closed_on=a.closed_on
            )
        ),
        args_with(
            (("period", "text", None), ("closed_on", "text", None)),
            required=("period", "closed_on"),
        ),
    ),
    (
        "reopen-period",
        "reopen a closed ledger month",
        record_handler(lambda a, c: actor_call(period_closes.reopen_period, c, a.period)),
        args_with((("period", "text", None),), required=("period",)),
    ),
)
