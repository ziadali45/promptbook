"""Final depth guard refusals: invalid input never lands."""

from __future__ import annotations

import sqlite3

from tests.conftest import act, make_performance, make_person, make_role, refuses

from promptbook.bill_approvals import approve_bill
from promptbook.box_office_shifts import open_box_office_shift
from promptbook.budget_reviews import review_production_budget
from promptbook.cash_counts import record_cash_count
from promptbook.comp_approvals import request_comp_tickets
from promptbook.crew_calls import call_crew
from promptbook.discrepancies import report_discrepancy
from promptbook.fight_calls import schedule_fight_call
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


def test_finance_guards(db: sqlite3.Connection) -> None:
    refuses(
        "count_counter",
        record_cash_count,
        db,
        counted_on="2027-03-08",
        counted_by=" ",
        expected_cents=100,
        counted_cents=100,
    )
    refuses(
        "count_amounts",
        record_cash_count,
        db,
        counted_on="2027-03-08",
        counted_by="priya",
        expected_cents=-1,
        counted_cents=100,
