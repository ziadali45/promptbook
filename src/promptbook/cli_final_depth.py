"""CLI leaves for final core depth registers.

Understudy swaps, refund requests, and rehearsal fight
calls register under productions beside the show-day
leaf tables.
"""

from __future__ import annotations

from promptbook import refund_requests, understudy_swaps
from promptbook.cli_core import actor_call, record_handler, require_conn
from promptbook.cli_specs import ID_ARGS, Leaf, args_with

_PERF = ("performance_id", "int", None)
FINAL_DEPTH_LEAVES: tuple[Leaf, ...] = (
    ("swap-confirm", "confirm an understudy cover",
     record_handler(lambda a, c: actor_call(
         understudy_swaps.confirm_understudy_swap, c, a.performance_id,
         a.role_id, a.person_id, reason=a.reason or "illness",
         announced=a.announced == "yes")),
     args_with((_PERF, ("role_id", "int", None), ("person_id", "int", None),
                ("reason", "text", None), ("announced", "flag", None)),
               required=("performance_id", "role_id", "person_id"))),
    ("swap-summary", "understudy cover summary",
     record_handler(lambda a, c: understudy_swaps.swap_summary(
         require_conn(c), a.performance_id)),
     args_with((_PERF,), required=("performance_id",))),
    ("swap-stand-down", "stand an understudy cover down",
     record_handler(lambda a, c: actor_call(
         understudy_swaps.stand_down_swap, c, a.id)), ID_ARGS),
    ("refund-request", "open a ticket refund request",
     record_handler(lambda a, c: actor_call(
         refund_requests.request_refund, c, a.sale_id,
         requested_on=a.requested_on, seats=a.seats or 1,
         amount_cents=a.amount_cents or 0,
         reason=a.reason or "customer_request")),
     args_with((("sale_id", "int", None), ("requested_on", "text", None),
                ("seats", "int", None), ("amount_cents", "int", None),
                ("reason", "text", None)),
               required=("sale_id", "requested_on"))),
    ("refund-decide", "approve or refuse a refund request",
     record_handler(lambda a, c: actor_call(
         refund_requests.decide_refund, c, a.id,
         approve=a.approve != "no")),
     args_with((("id", "int", None), ("approve", "flag", None)),
               required=("id",))),
    ("refund-pay", "pay an approved refund",
     record_handler(lambda a, c: actor_call(
         refund_requests.pay_refund, c, a.id)), ID_ARGS),
    ("refund-liability", "promised versus paid refunds",
     record_handler(lambda a, c: refund_requests.refund_liability(
         require_conn(c))), args_with(())),
)
