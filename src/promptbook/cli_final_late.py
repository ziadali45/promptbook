"""CLI leaves for late final core depth registers.

Crew calls, bill approvals, budget reviews, comps,
latecomer holds, payment plans, room setups, photo
calls, and discrepancies register under productions.
"""

from __future__ import annotations

from promptbook import (
    bill_approvals,
    budget_reviews,
    comp_approvals,
    crew_calls,
    discrepancies,
    latecomer_holds,
    payment_plans,
    photo_calls,
    room_setups,
)
from promptbook.cli_core import actor_call, record_handler, require_conn
from promptbook.cli_specs import ID_ARGS, Leaf, args_with

_PERF = ("performance_id", "int", None)
FINAL_LATE_LEAVES: tuple[Leaf, ...] = (
    ("crew-call", "call a crew department",
     record_handler(lambda a, c: actor_call(
         crew_calls.call_crew, c, a.performance_id,
         department=a.department, call_at=a.call_at,
         headcount=a.headcount or 0)),
     args_with((_PERF, ("department", "text", None),
                ("call_at", "text", None), ("headcount", "int", None)),
               required=("performance_id", "department", "call_at",
                         "headcount"))),
    ("crew-arrivals", "record crew arrivals",
     record_handler(lambda a, c: actor_call(
         crew_calls.record_crew_arrivals, c, a.id,
         arrived_count=a.arrived_count or 0)),
     args_with((("id", "int", None), ("arrived_count", "int", None)),
               required=("id", "arrived_count"))),
    ("crew-summary", "crew call summary",
     record_handler(lambda a, c: crew_calls.crew_call_summary(
         require_conn(c), a.performance_id)),
     args_with((_PERF,), required=("performance_id",))),
    ("bill-approve", "approve or reject a supplier bill",
     record_handler(lambda a, c: actor_call(
         bill_approvals.approve_bill, c, a.id, approver=a.approver,
         decided_on=a.decided_on, approve=a.approve != "no")),
     args_with((("id", "int", None), ("approver", "text", None),
                ("decided_on", "text", None), ("approve", "flag", None)),
