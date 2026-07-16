"""CLI leaves for final core depth registers.

Understudy swaps, refund requests, and rehearsal fight
calls register under productions beside the show-day
leaf tables.
"""

from __future__ import annotations

from promptbook import (
    bill_approvals,
    box_office_shifts,
    budget_reviews,
    comp_approvals,
    crew_calls,
    discrepancies,
    fight_calls,
    grant_claims,
    invoice_reminders,
    late_arrivals,
    latecomer_holds,
    load_ins,
    payment_plans,
    photo_calls,
    price_changes,
    refund_requests,
    room_setups,
    royalty_statements,
    scene_timings,
    understudy_swaps,
)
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
    ("fight-call", "schedule a rehearsal fight call",
     record_handler(lambda a, c: actor_call(
         fight_calls.schedule_fight_call, c, a.rehearsal_id,
         fight_director=a.fight_director or "",
         participants=a.participants or 0,
         duration_minutes=a.duration_minutes or 0)),
     args_with((("rehearsal_id", "int", None),
                ("fight_director", "text", None),
                ("participants", "int", None),
                ("duration_minutes", "int", None)),
               required=("rehearsal_id",))),
    ("fight-complete", "complete a fight call",
     record_handler(lambda a, c: actor_call(
         fight_calls.complete_fight_call, c, a.id,
         weapons_checked=a.weapons_checked == "yes")),
     args_with((("id", "int", None), ("weapons_checked", "flag", None)),
               required=("id",))),
    ("fight-summary", "fight call summary for a production",
     record_handler(lambda a, c: fight_calls.fight_call_summary(
         require_conn(c), a.id)), ID_ARGS),
    ("royalty-draft", "draft a royalty statement",
     record_handler(lambda a, c: actor_call(
         royalty_statements.draft_royalty_statement, c, a.id,
         period_label=a.period_label, gross_cents=a.gross_cents or 0,
         rate_bp=a.rate_bp or 0)),
     args_with((("id", "int", None), ("period_label", "text", None),
                ("gross_cents", "int", None), ("rate_bp", "int", None)),
               required=("id", "period_label"))),
    ("royalty-issue", "issue a royalty statement",
     record_handler(lambda a, c: actor_call(
         royalty_statements.issue_royalty_statement, c, a.id,
         issued_on=a.issued_on)),
     args_with((("id", "int", None), ("issued_on", "text", None)),
               required=("id", "issued_on"))),
    ("royalty-pay", "pay an issued royalty statement",
     record_handler(lambda a, c: actor_call(
         royalty_statements.pay_royalty_statement, c, a.id)), ID_ARGS),
    ("royalty-summary", "royalty summary for a production",
     record_handler(lambda a, c: royalty_statements.royalty_summary(
         require_conn(c), a.id)), ID_ARGS),
    ("reminder-send", "send an invoice reminder",
     record_handler(lambda a, c: actor_call(
         invoice_reminders.send_invoice_reminder, c, a.id,
         sent_on=a.sent_on, channel=a.channel or "email")),
     args_with((("id", "int", None), ("sent_on", "text", None),
                ("channel", "text", None)),
               required=("id", "sent_on"))),
    ("reminder-ack", "record a reminder outcome",
     record_handler(lambda a, c: actor_call(
         invoice_reminders.acknowledge_reminder, c, a.id,
         bounced=a.bounced == "yes")),
     args_with((("id", "int", None), ("bounced", "flag", None)),
               required=("id",))),
    ("reminder-summary", "invoice reminder summary",
     record_handler(lambda a, c: invoice_reminders.reminder_summary(
         require_conn(c))), args_with(())),
    ("late-record", "record a rehearsal late arrival",
     record_handler(lambda a, c: actor_call(
         late_arrivals.record_late_arrival, c, a.rehearsal_id,
         a.person_id, minutes_late=a.minutes_late or 0,
         reason=a.reason or "transport")),
     args_with((("rehearsal_id", "int", None),
                ("person_id", "int", None),
                ("minutes_late", "int", None), ("reason", "text", None)),
               required=("rehearsal_id", "person_id", "minutes_late"))),
    ("late-excuse", "excuse or warn a late arrival",
     record_handler(lambda a, c: actor_call(
         late_arrivals.excuse_late_arrival, c, a.id,
         warn=a.warn == "yes")),
     args_with((("id", "int", None), ("warn", "flag", None)),
               required=("id",))),
    ("late-summary", "late arrival summary for a production",
     record_handler(lambda a, c: late_arrivals.late_arrival_summary(
         require_conn(c), a.id)), ID_ARGS),
    ("shift-open", "open a box office shift",
     record_handler(lambda a, c: actor_call(
         box_office_shifts.open_box_office_shift, c, a.performance_id,
         cashier=a.cashier, opened_at=a.opened_at,
         expected_cents=a.expected_cents or 0)),
     args_with((_PERF, ("cashier", "text", None),
                ("opened_at", "text", None),
                ("expected_cents", "int", None)),
               required=("performance_id", "cashier", "opened_at"))),
    ("shift-close", "close a box office shift",
     record_handler(lambda a, c: actor_call(
         box_office_shifts.close_box_office_shift, c, a.id,
         closed_at=a.closed_at, counted_cents=a.counted_cents or 0)),
     args_with((("id", "int", None), ("closed_at", "text", None),
                ("counted_cents", "int", None)),
               required=("id", "closed_at"))),
    ("shift-summary", "box office shift summary",
     record_handler(lambda a, c: box_office_shifts.shift_summary(
         require_conn(c), a.performance_id)),
     args_with((_PERF,), required=("performance_id",))),
    ("load-in-plan", "plan a production load-in",
     record_handler(lambda a, c: actor_call(
         load_ins.plan_load_in, c, a.id, a.venue_id,
         load_in_on=a.load_in_on, crew_size=a.crew_size or 0,
         truck_count=a.truck_count or 0)),
     args_with((("id", "int", None), ("venue_id", "int", None),
                ("load_in_on", "text", None), ("crew_size", "int", None),
                ("truck_count", "int", None)),
               required=("id", "venue_id", "load_in_on"))),
    ("load-in-advance", "arrive or complete a load-in",
     record_handler(lambda a, c: actor_call(
         load_ins.advance_load_in, c, a.id,
         complete=a.complete == "yes")),
     args_with((("id", "int", None), ("complete", "flag", None)),
               required=("id",))),
    ("load-in-summary", "load-in summary for a production",
     record_handler(lambda a, c: load_ins.load_in_summary(
         require_conn(c), a.id)), ID_ARGS),
    ("price-change", "change a ticket type price",
     record_handler(lambda a, c: actor_call(
         price_changes.change_ticket_price, c, a.id,
         changed_on=a.changed_on,
         new_price_cents=a.new_price_cents or 0,
         reason=a.reason or "dynamic")),
     args_with((("id", "int", None), ("changed_on", "text", None),
                ("new_price_cents", "int", None), ("reason", "text", None)),
               required=("id", "changed_on", "new_price_cents"))),
    ("price-revert", "revert a ticket price change",
     record_handler(lambda a, c: actor_call(
         price_changes.revert_price_change, c, a.id)), ID_ARGS),
    ("price-summary", "ticket price movement summary",
     record_handler(lambda a, c: price_changes.price_change_summary(
         require_conn(c))), args_with(())),
    ("claim-submit", "submit a grant claim",
     record_handler(lambda a, c: actor_call(
         grant_claims.submit_grant_claim, c, a.id,
         claimed_on=a.claimed_on, amount_cents=a.amount_cents or 0,
         evidence_ref=a.evidence_ref or "")),
     args_with((("id", "int", None), ("claimed_on", "text", None),
                ("amount_cents", "int", None),
                ("evidence_ref", "text", None)),
               required=("id", "claimed_on", "amount_cents"))),
    ("claim-decide", "approve or reject a grant claim",
     record_handler(lambda a, c: actor_call(
         grant_claims.decide_grant_claim, c, a.id,
         approve=a.approve != "no")),
     args_with((("id", "int", None), ("approve", "flag", None)),
               required=("id",))),
    ("claim-pay", "pay an approved grant claim",
     record_handler(lambda a, c: actor_call(
         grant_claims.pay_grant_claim, c, a.id)), ID_ARGS),
    ("claim-summary", "grant claim summary",
     record_handler(lambda a, c: grant_claims.grant_claim_summary(
         require_conn(c), a.id)), ID_ARGS),
    ("timing-record", "record a rehearsal scene timing",
     record_handler(lambda a, c: actor_call(
         scene_timings.record_scene_timing, c, a.rehearsal_id,
         a.scene_id, timed_seconds=a.timed_seconds or 0,
         target_seconds=a.target_seconds or 0)),
     args_with((("rehearsal_id", "int", None), ("scene_id", "int", None),
                ("timed_seconds", "int", None),
                ("target_seconds", "int", None)),
               required=("rehearsal_id", "scene_id", "timed_seconds"))),
    ("timing-lock", "lock a scene timing",
     record_handler(lambda a, c: actor_call(
         scene_timings.lock_scene_timing, c, a.id)), ID_ARGS),
    ("timing-summary", "scene timing summary for a rehearsal",
     record_handler(lambda a, c: scene_timings.scene_timing_summary(
         require_conn(c), a.id)), ID_ARGS),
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
)
