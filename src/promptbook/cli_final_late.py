"""CLI leaves for late final core depth registers.

Crew calls, bill approvals, budget reviews, comps,
latecomer holds, payment plans, room setups, photo
calls, and discrepancies register under productions.
"""

from __future__ import annotations

from promptbook import (
    bill_approvals,
    budget_reviews,
    cash_counts,
    comp_approvals,
    crew_calls,
    discrepancies,
    latecomer_holds,
    payment_plans,
    photo_calls,
    recording_consents,
    room_setups,
    seat_upgrades,
    warmups,
)
from promptbook.cli_core import actor_call, record_handler, require_conn
from promptbook.cli_specs import ID_ARGS, Leaf, args_with

_PERF = ("performance_id", "int", None)
# fmt: off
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
               required=("id", "approver", "decided_on"))),
    ("bill-approval-summary", "bill approval summary",
     record_handler(lambda a, c: bill_approvals.bill_approval_summary(
         require_conn(c))), args_with(())),
    ("budget-review", "review a production budget",
     record_handler(lambda a, c: actor_call(
         budget_reviews.review_production_budget, c, a.id,
         reviewed_on=a.reviewed_on, reviewer=a.reviewer)),
     args_with((("id", "int", None), ("reviewed_on", "text", None),
                ("reviewer", "text", None)),
               required=("id", "reviewed_on", "reviewer"))),
    ("budget-review-close", "close a budget review",
     record_handler(lambda a, c: actor_call(
         budget_reviews.close_budget_review, c, a.id)), ID_ARGS),
    ("budget-review-summary", "budget review summary",
     record_handler(lambda a, c: budget_reviews.budget_review_summary(
         require_conn(c), a.id)), ID_ARGS),
    ("comp-request", "request complimentary tickets",
     record_handler(lambda a, c: actor_call(
         comp_approvals.request_comp_tickets, c, a.performance_id,
         seats=a.seats or 1, reason=a.reason or "press")),
     args_with((_PERF, ("seats", "int", None), ("reason", "text", None)),
               required=("performance_id",))),
    ("comp-decide", "approve or refuse comp tickets",
     record_handler(lambda a, c: actor_call(
         comp_approvals.decide_comp_tickets, c, a.id,
         approve=a.approve != "no")),
     args_with((("id", "int", None), ("approve", "flag", None)),
               required=("id",))),
    ("comp-summary", "comp ticket summary",
     record_handler(lambda a, c: comp_approvals.comp_summary(
         require_conn(c), a.performance_id)),
     args_with((_PERF,), required=("performance_id",))),
    ("hold-seats", "hold seats for latecomers",
     record_handler(lambda a, c: actor_call(
         latecomer_holds.hold_latecomer_seats, c, a.performance_id,
         party_name=a.party_name, held_until=a.held_until,
         seats=a.seats or 1)),
     args_with((_PERF, ("party_name", "text", None),
                ("held_until", "text", None), ("seats", "int", None)),
               required=("performance_id", "party_name", "held_until"))),
    ("hold-settle", "settle a latecomer hold",
     record_handler(lambda a, c: actor_call(
         latecomer_holds.settle_latecomer_hold, c, a.id,
         outcome=a.outcome or "seated")),
     args_with((("id", "int", None), ("outcome", "text", None)),
               required=("id",))),
    ("hold-summary", "latecomer hold summary",
     record_handler(lambda a, c: latecomer_holds.latecomer_hold_summary(
         require_conn(c), a.performance_id)),
     args_with((_PERF,), required=("performance_id",))),
    ("plan-create", "create an invoice payment plan",
     record_handler(lambda a, c: actor_call(
         payment_plans.create_payment_plan, c, a.id,
         instalments=a.instalments or 0, first_due_on=a.first_due_on)),
     args_with((("id", "int", None), ("instalments", "int", None),
                ("first_due_on", "text", None)),
               required=("id", "instalments", "first_due_on"))),
    ("plan-pay", "pay one plan instalment",
     record_handler(lambda a, c: actor_call(
         payment_plans.pay_instalment, c, a.id)), ID_ARGS),
    ("plan-summary", "payment plan summary",
     record_handler(lambda a, c: payment_plans.payment_plan_summary(
         require_conn(c))), args_with(())),
    ("setup-plan", "plan a rehearsal room setup",
     record_handler(lambda a, c: actor_call(
         room_setups.plan_room_setup, c, a.rehearsal_id,
         layout=a.layout or "thrust", chairs=a.chairs or 0,
         tables=a.tables or 0, setup_minutes=a.setup_minutes or 0)),
     args_with((("rehearsal_id", "int", None), ("layout", "text", None),
                ("chairs", "int", None), ("tables", "int", None),
                ("setup_minutes", "int", None)),
               required=("rehearsal_id",))),
    ("setup-advance", "ready or strike a room setup",
     record_handler(lambda a, c: actor_call(
         room_setups.advance_room_setup, c, a.id,
         strike=a.strike == "yes")),
     args_with((("id", "int", None), ("strike", "flag", None)),
               required=("id",))),
    ("setup-summary", "room setup summary for a production",
     record_handler(lambda a, c: room_setups.room_setup_summary(
         require_conn(c), a.id)), ID_ARGS),
    ("photo-plan", "plan a production photo call",
     record_handler(lambda a, c: actor_call(
         photo_calls.plan_photo_call, c, a.id, called_on=a.called_on,
         photographer=a.photographer or "",
         scenes_planned=a.scenes_planned or 0)),
     args_with((("id", "int", None), ("called_on", "text", None),
                ("photographer", "text", None),
                ("scenes_planned", "int", None)),
               required=("id", "called_on", "scenes_planned"))),
    ("photo-complete", "complete a photo call",
     record_handler(lambda a, c: actor_call(
         photo_calls.complete_photo_call, c, a.id,
         scenes_shot=a.scenes_shot or 0)),
     args_with((("id", "int", None), ("scenes_shot", "int", None)),
               required=("id", "scenes_shot"))),
    ("photo-summary", "photo call summary for a production",
     record_handler(lambda a, c: photo_calls.photo_call_summary(
         require_conn(c), a.id)), ID_ARGS),
    ("discrepancy-report", "report a till discrepancy",
     record_handler(lambda a, c: actor_call(
         discrepancies.report_discrepancy, c, a.performance_id,
         reported_on=a.reported_on,
         expected_cents=a.expected_cents or 0,
         counted_cents=a.counted_cents or 0)),
     args_with((_PERF, ("reported_on", "text", None),
                ("expected_cents", "int", None),
                ("counted_cents", "int", None)),
               required=("performance_id", "reported_on"))),
    ("discrepancy-explain", "explain a till discrepancy",
     record_handler(lambda a, c: actor_call(
         discrepancies.explain_discrepancy, c, a.id,
         write_off=a.write_off == "yes")),
     args_with((("id", "int", None), ("write_off", "flag", None)),
               required=("id",))),
    ("discrepancy-summary", "till discrepancy summary",
     record_handler(lambda a, c: discrepancies.discrepancy_summary(
         require_conn(c))), args_with(())),
    ("consent-grant", "grant a recording consent",
     record_handler(lambda a, c: actor_call(
         recording_consents.grant_recording_consent, c, a.id,
         a.person_id, granted_on=a.granted_on,
         scope=a.scope or "archive", expires_on=a.expires_on)),
     args_with((("id", "int", None), ("person_id", "int", None),
                ("granted_on", "text", None), ("scope", "text", None),
                ("expires_on", "text", None)),
               required=("id", "person_id", "granted_on"))),
    ("consent-withdraw", "withdraw a recording consent",
     record_handler(lambda a, c: actor_call(
         recording_consents.withdraw_recording_consent, c, a.id)),
     ID_ARGS),
    ("consent-summary", "recording consent summary",
     record_handler(lambda a, c: recording_consents.recording_consent_summary(
         require_conn(c), a.id)), ID_ARGS),
    ("cash-count", "record a finance cash count",
     record_handler(lambda a, c: actor_call(
         cash_counts.record_cash_count, c, counted_on=a.counted_on,
         counted_by=a.counted_by,
         expected_cents=a.expected_cents or 0,
         counted_cents=a.counted_cents or 0)),
     args_with((("counted_on", "text", None), ("counted_by", "text", None),
                ("expected_cents", "int", None),
                ("counted_cents", "int", None)),
               required=("counted_on", "counted_by"))),
    ("cash-verify", "verify a cash count",
     record_handler(lambda a, c: actor_call(
         cash_counts.verify_cash_count, c, a.id)), ID_ARGS),
    ("cash-summary", "cash count summary",
     record_handler(lambda a, c: cash_counts.cash_count_summary(
         require_conn(c))), args_with(())),
    ("seat-upgrade", "upgrade a sale to better seats",
     record_handler(lambda a, c: actor_call(
         seat_upgrades.upgrade_seats, c, a.sale_id,
         upgraded_on=a.upgraded_on, from_section=a.from_section,
         to_section=a.to_section, fee_cents=a.fee_cents or 0)),
     args_with((("sale_id", "int", None), ("upgraded_on", "text", None),
                ("from_section", "text", None),
                ("to_section", "text", None), ("fee_cents", "int", None)),
               required=("sale_id", "upgraded_on", "from_section",
                         "to_section"))),
    ("seat-upgrade-reverse", "reverse a seat upgrade",
     record_handler(lambda a, c: actor_call(
         seat_upgrades.reverse_seat_upgrade, c, a.id)), ID_ARGS),
    ("seat-upgrade-summary", "seat upgrade summary",
     record_handler(lambda a, c: seat_upgrades.seat_upgrade_summary(
         require_conn(c))), args_with(())),
    ("warmup-plan", "plan a rehearsal warmup",
     record_handler(lambda a, c: actor_call(
         warmups.plan_warmup, c, a.rehearsal_id,
         kind=a.kind or "vocal", led_by=a.led_by or "",
         minutes=a.minutes or 0, participants=a.participants or 0)),
     args_with((("rehearsal_id", "int", None), ("kind", "text", None),
                ("led_by", "text", None), ("minutes", "int", None),
                ("participants", "int", None)),
               required=("rehearsal_id",))),
    ("warmup-settle", "settle a rehearsal warmup",
     record_handler(lambda a, c: actor_call(
         warmups.settle_warmup, c, a.id, skipped=a.skipped == "yes")),
     args_with((("id", "int", None), ("skipped", "flag", None)),
               required=("id",))),
    ("warmup-summary", "warmup summary for a production",
     record_handler(lambda a, c: warmups.warmup_summary(
         require_conn(c), a.id)), ID_ARGS),
)
# fmt: on
