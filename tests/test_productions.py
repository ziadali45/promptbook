"""Productions, people, and rehearsals."""

from __future__ import annotations

import sqlite3

from conftest import act, make_person, make_production, raises_code
from promptbook.people import (
    get_person,
    kind_summary,
    list_people,
    set_person_active,
    update_person,
)
from promptbook.productions import (
    get_production,
    list_productions,
    opening_between,
    set_production_active,
    set_production_status,
    status_summary,
    update_production,
)
from promptbook.rehearsals import list_rehearsals, rehearsals_between, schedule_rehearsal


# fmt: off
def test_production_flow(db: sqlite3.Connection) -> None:
    production = make_production(db)
    assert get_production(db, production.id).status == "planned"
    assert list_productions(db, status="planned").total == 1
    act(update_production, db, production.id, notes="touring")
    assert get_production(db, production.id).notes == "touring"
    with raises_code("production_transition_invalid"):
        act(set_production_status, db, production.id,
            status="running")
    with raises_code("production_status_invalid"):
        act(set_production_status, db, production.id,
            status="open")
    for status in ("casting", "rehearsing", "tech", "running",
                   "closed"):
        act(set_production_status, db, production.id,
            status=status)
    assert status_summary(db)[0]["status"] == "closed"
    opening = opening_between(db, since="2027-03-01",
                              until="2027-03-31")
    assert opening[0]["code"] == "PROD-HAMLET"
    with raises_code("production_dates_inverted"):
        make_production(db, code="PROD-OTHER",
                        opens_on="2027-04-10",
                        closes_on="2027-04-01")
    act(set_production_active, db, production.id, active=False)
    assert list_productions(db, active=True).total == 0
# fmt: on


# fmt: off
def test_people_and_rehearsals(db: sqlite3.Connection) -> None:
    production = make_production(db)
    person = make_person(db)
    assert get_person(db, person.id).kind == "actor"
    assert list_people(db, kind="actor").total == 1
    act(update_person, db, person.id, email="ada@example.org")
    assert get_person(db, person.id).email == "ada@example.org"
    assert kind_summary(db)[0]["people"] == 1
    rehearsal = act(schedule_rehearsal, db, production.id,
                    rehearsal_on="2027-02-01", starts_at="18:00",
                    ends_at="21:00", venue="Studio 1",
                    called_by="sam", focus="Act 1")
    assert rehearsal.starts_at == "18:00"
    assert list_rehearsals(db, production.id).total == 1
    with raises_code("rehearsal_times_inverted"):
        act(schedule_rehearsal, db, production.id,
            rehearsal_on="2027-02-02", starts_at="21:00",
            ends_at="18:00", called_by="sam")
    between = rehearsals_between(db, since="2027-02-01",
                                 until="2027-02-28")
    assert between[0]["production_code"] == "PROD-HAMLET"
    act(set_person_active, db, person.id, active=False)
    assert kind_summary(db) == []
# fmt: on
