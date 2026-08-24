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
    act(
        record_cash_count,
        db,
        counted_on="2027-03-08",
        counted_by="priya",
        expected_cents=1000,
        counted_cents=1000,
    )
    assert list_cash_counts(db).total == 1
    assert list_cash_counts(db, status="flagged").total == 0
    act(request_comp_tickets, db, lister_performance, seats=2)
    assert list_comp_approvals(db, lister_performance).total == 1
    act(
        call_crew,
        db,
        lister_performance,
        department="stage",
        call_at="18:00",
        headcount=4,
    )
    assert list_crew_calls(db, lister_performance).total == 1
    act(
        report_discrepancy,
        db,
        lister_performance,
        reported_on="2027-03-02",
        expected_cents=5000,
        counted_cents=4900,
    )
    assert list_discrepancies(db, lister_performance).total == 1
    act(
        hold_latecomer_seats,
        db,
        lister_performance,
        party_name="Smith",
        held_until="19:45",
        seats=2,
    )
    assert list_latecomer_holds(db, lister_performance).total == 1
    act(
        plan_photo_call,
        db,
        show.id,
        called_on="2027-02-27",
        scenes_planned=5,
    )
    assert list_photo_calls(db, show.id).total == 1
    ada = make_person(db)
    act(
        grant_recording_consent,
        db,
        show.id,
        ada.id,
        granted_on="2027-02-20",
    )
    assert list_recording_consents(db, show.id).total == 1
    rehearsal = act(
        schedule_rehearsal,
        db,
        show.id,
        rehearsal_on="2027-02-27",
        starts_at="10:00",
        ends_at="13:00",
        called_by="director",
    )
    act(plan_room_setup, db, rehearsal.id, layout="studio", chairs=10)
    assert list_room_setups(db, rehearsal.id).total == 1
    scene = act(
        create_scene,
        db,
        show.id,
        act_number=1,
        scene_number=1,
        title="Opening",
    )
    act(record_scene_timing, db, rehearsal.id, scene.id, timed_seconds=300)
    assert list_scene_timings(db, rehearsal.id).total == 1
    act(plan_warmup, db, rehearsal.id, kind="vocal", minutes=10)
    assert list_warmups(db, rehearsal.id).total == 1
    assert list_warmups(db, rehearsal.id, status="done").total == 0
