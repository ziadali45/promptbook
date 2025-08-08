"""CLI leaves for core depth: waitlist, transfers, credits."""

from __future__ import annotations

from promptbook import waitlist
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
