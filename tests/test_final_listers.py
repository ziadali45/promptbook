"""Final depth listers: paging and status filters."""

from __future__ import annotations

import sqlite3

from tests.conftest import act, make_person

from promptbook.cash_counts import list_cash_counts, record_cash_count
from promptbook.comp_approvals import list_comp_approvals, request_comp_tickets
from promptbook.crew_calls import call_crew, list_crew_calls
from promptbook.discrepancies import list_discrepancies, report_discrepancy
from promptbook.latecomer_holds import hold_latecomer_seats, list_latecomer_holds
from promptbook.performances import schedule_performance
from promptbook.photo_calls import list_photo_calls, plan_photo_call
from promptbook.productions import Production
from promptbook.recording_consents import (
    grant_recording_consent,
    list_recording_consents,
)
from promptbook.rehearsals import schedule_rehearsal
from promptbook.room_setups import list_room_setups, plan_room_setup
from promptbook.scene_timings import list_scene_timings, record_scene_timing
from promptbook.scenes import create_scene
from promptbook.venues import create_venue
from promptbook.warmups import list_warmups, plan_warmup


def test_final_listers(db: sqlite3.Connection, show: Production) -> None:
    venue = act(create_venue, db, code="VEN-LIST", name="Grand", capacity=100)
    performance = act(
        schedule_performance,
        db,
        show.id,
        venue.id,
        performance_on="2027-03-01",
        starts_at="19:30",
        doors_at="19:00",
    )
    lister_performance = performance.id
