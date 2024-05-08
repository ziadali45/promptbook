"""Audition sessions, auditionees, scores, and decisions."""

from __future__ import annotations

import sqlite3

from conftest import act, make_production, make_role, raises_code
from promptbook.auditions import create_session, list_sessions, set_session_status


def test_create_session_defaults_and_window(db: sqlite3.Connection) -> None:
    hamlet = make_production(db)
    lead = make_role(db, hamlet.id)
    morning = act(
        create_session,
        db,
        hamlet.id,
        session_on="2027-02-10",
        starts_at="10:00",
        ends_at="13:00",
        role_id=lead.id,
        venue="Studio 2",
    )
    assert morning.status == "scheduled"
    assert morning.capacity == 12
    assert morning.venue == "Studio 2"
    with raises_code("audition_window_invalid"):
        act(
            create_session,
            db,
            hamlet.id,
            session_on="2027-02-11",
            starts_at="13:00",
            ends_at="10:00",
        )
    opened = act(set_session_status, db, morning.id, status="open")
    assert opened.status == "open"
    assert [s.id for s in list_sessions(db, hamlet.id).items] == [morning.id]
