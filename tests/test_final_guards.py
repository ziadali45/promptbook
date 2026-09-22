"""Final depth guard refusals: invalid input never lands."""

from __future__ import annotations

import sqlite3

from tests.conftest import act, make_performance, make_person, make_role, refuses

from promptbook.bill_approvals import approve_bill
from promptbook.box_office_shifts import close_box_office_shift, open_box_office_shift
from promptbook.budget_reviews import review_production_budget
from promptbook.cash_counts import record_cash_count
from promptbook.comp_approvals import request_comp_tickets
from promptbook.crew_calls import call_crew
from promptbook.design_approvals import approve_design
from promptbook.director_notes import add_director_note
from promptbook.discrepancies import report_discrepancy
from promptbook.dressing_rooms import assign_dressing_room
from promptbook.expense_claims import submit_expense_claim
from promptbook.fight_calls import complete_fight_call, schedule_fight_call
from promptbook.follow_spots import assign_follow_spot
from promptbook.grant_claims import submit_grant_claim
from promptbook.grants import create_grant
from promptbook.invoice_reminders import send_invoice_reminder
from promptbook.invoices import create_bill, create_invoice
from promptbook.late_arrivals import record_late_arrival
from promptbook.latecomer_holds import hold_latecomer_seats
from promptbook.load_ins import plan_load_in
from promptbook.payment_plans import create_payment_plan
from promptbook.photo_calls import plan_photo_call
from promptbook.productions import Production
from promptbook.recording_consents import grant_recording_consent
from promptbook.rehearsals import schedule_rehearsal
from promptbook.room_setups import plan_room_setup
from promptbook.royalty_statements import draft_royalty_statement
from promptbook.scene_timings import record_scene_timing
from promptbook.scenes import create_scene
from promptbook.understudy_swaps import confirm_understudy_swap
from promptbook.venues import create_venue
from promptbook.warmups import plan_warmup


# fmt: off
def test_finance_guards(db: sqlite3.Connection) -> None:
    refuses("count_counter", record_cash_count, db, counted_on="2027-03-08",
            counted_by=" ", expected_cents=100, counted_cents=100)
    refuses("count_amounts", record_cash_count, db, counted_on="2027-03-08",
            counted_by="priya", expected_cents=-1, counted_cents=100)
    bill = act(create_bill, db, supplier="Props Co", received_on="2027-03-01",
               due_on="2027-03-31", amount_cents="100.00", category="props")
    refuses("approval_approver", approve_bill, db, bill.id, approver=" ",
            decided_on="2027-03-05")
    invoice = act(create_invoice, db, code="INV-GUARD", customer="School",
                  issued_on="2027-03-01", due_on="2027-03-31",
                  amount_cents="100.00")
    refuses("reminder_channel", send_invoice_reminder, db, invoice.id,
            sent_on="2027-04-02", channel="pigeon")
    refuses("plan_instalments", create_payment_plan, db, invoice.id,
            instalments=25, first_due_on="2027-04-15")
    grant = act(create_grant, db, code="G-GUARD", funder="Arts Council",
                restricted=False, purpose="general", amount_cents="1000.00")
    refuses("claim_amount", submit_grant_claim, db, grant.id,
            claimed_on="2027-03-10", amount_cents=0, evidence_ref="receipts")


def test_production_guards(db: sqlite3.Connection, show: Production) -> None:
    refuses("royalty_period", draft_royalty_statement, db, show.id,
            period_label=" ", gross_cents=100, rate_bp=800)
    refuses("royalty_gross", draft_royalty_statement, db, show.id,
            period_label="2027-03", gross_cents=-1, rate_bp=800)
    refuses("photo_scenes", plan_photo_call, db, show.id,
            called_on="2027-02-27", scenes_planned=0)
    refuses("review_reviewer", review_production_budget, db, show.id,
            reviewed_on="2027-03-15", reviewer=" ")
    venue = act(create_venue, db, code="VEN-GUARD", name="Grand", capacity=100)
    refuses("load_in_size", plan_load_in, db, show.id, venue.id,
            load_in_on="2027-02-24", crew_size=-1)
    person = make_person(db)
    refuses("consent_scope", grant_recording_consent, db, show.id, person.id,
            granted_on="2027-02-20", scope="streaming")
    rehearsal = act(schedule_rehearsal, db, show.id, rehearsal_on="2027-02-25",
                    starts_at="18:00", ends_at="21:00", called_by="director")
    refuses("fight_call_size", schedule_fight_call, db, rehearsal.id,
            participants=-1)
    refuses("late_reason", record_late_arrival, db, rehearsal.id, person.id,
            minutes_late=10, reason="traffic")
    refuses("late_minutes", record_late_arrival, db, rehearsal.id, person.id,
            minutes_late=0)
    refuses("setup_layout", plan_room_setup, db, rehearsal.id, layout="arena")
    refuses("setup_counts", plan_room_setup, db, rehearsal.id, layout="studio",
            chairs=-1)
    refuses("warmup_kind", plan_warmup, db, rehearsal.id, kind="yoga")
    refuses("warmup_counts", plan_warmup, db, rehearsal.id, minutes=-5)
    scene = act(create_scene, db, show.id, act_number=1, scene_number=1,
                title="Opening")
    refuses("timing_seconds", record_scene_timing, db, rehearsal.id, scene.id,
            timed_seconds=0)
    refuses("timing_target", record_scene_timing, db, rehearsal.id, scene.id,
            timed_seconds=60, target_seconds=-1)


def test_performance_guards(db: sqlite3.Connection) -> None:
    production_id, performance_id = make_performance(db, capacity=100)
    refuses("shift_cashier", open_box_office_shift, db, performance_id,
            cashier=" ", opened_at="18:00", expected_cents=1000)
    refuses("shift_expected", open_box_office_shift, db, performance_id,
            cashier="priya", opened_at="18:00", expected_cents=-1)
    refuses("crew_department", call_crew, db, performance_id,
            department="catering", call_at="18:00", headcount=2)
    refuses("crew_headcount", call_crew, db, performance_id,
            department="stage", call_at="18:00", headcount=0)
    refuses("comp_reason", request_comp_tickets, db, performance_id, seats=2,
            reason="family")
    refuses("hold_party", hold_latecomer_seats, db, performance_id,
            party_name=" ", held_until="19:45", seats=2)
    refuses("discrepancy_amounts", report_discrepancy, db, performance_id,
            reported_on="2027-03-02", expected_cents=-1, counted_cents=100)
    role = make_role(db, production_id)
    cover = make_person(db, code="PER-COVER", name="Cover")
    refuses("swap_reason", confirm_understudy_swap, db, performance_id,
            role.id, cover.id, reason="holiday")
    refuses("comp_seats", request_comp_tickets, db, performance_id, seats=0)
    shift = act(open_box_office_shift, db, performance_id, cashier="priya",
                opened_at="18:00", expected_cents=1000)
    refuses("shift_counted", close_box_office_shift, db, shift.id,
            closed_at="22:00", counted_cents=-1)
    refuses("follow_spot_operator", assign_follow_spot, db, performance_id,
            operator_name=" ")
    refuses("design_area", approve_design, db, production_id, area="video",
            approved_on="2027-02-20")
    refuses("dressing_room_empty", assign_dressing_room, db, production_id,
            cover.id, room=" ")
    refuses("expense_category", submit_expense_claim, db, cover.id,
            submitted_on="2027-03-10", amount_cents="10.00", category=" ")


def test_rehearsal_guards(db: sqlite3.Connection, show: Production) -> None:
    rehearsal = act(schedule_rehearsal, db, show.id, rehearsal_on="2027-02-26",
                    starts_at="18:00", ends_at="21:00", called_by="director")
    call = act(schedule_fight_call, db, rehearsal.id, participants=4)
    refuses("fight_director", complete_fight_call, db, call.id,
            weapons_checked=True)
    refuses("director_note_priority", add_director_note, db, rehearsal.id,
            note="Tighten the duel", priority="urgent")


def test_module_entrypoint(monkeypatch) -> None:
    import runpy

    monkeypatch.setattr("sys.argv", ["promptbook", "version"])
    try:
        runpy.run_module("promptbook", run_name="__main__")
    except SystemExit as exit_error:
        assert exit_error.code == 0
# fmt: on
