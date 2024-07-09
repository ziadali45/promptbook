"""Company-operations analytics reports."""

from __future__ import annotations

import sqlite3

from conftest import act, make_production
from promptbook.analytics_company import audition_funnel
from promptbook.auditions import book_auditionee, create_session, set_auditionee_status


def test_audition_funnel(db: sqlite3.Connection) -> None:
    show = make_production(db, code="PROD-FUNNEL", title="Funnel")
    day = act(
        create_session,
        db,
        show.id,
        session_on="2027-02-10",
        starts_at="10:00",
        ends_at="12:00",
    )
    first = act(book_auditionee, db, day.id, name="Ana", slot_at="10:10")
    act(book_auditionee, db, day.id, name="Ben", slot_at="10:30")
    act(set_auditionee_status, db, first.id, status="seen")
    rows = audition_funnel(db, since="2027-02-01", until="2027-02-28")
    assert rows[0]["booked"] == 2
    assert rows[0]["seen"] == 1
    assert rows[0]["seen_bp"] == 5000
