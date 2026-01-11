"""Director notes: rehearsal work list and closure."""

from __future__ import annotations

import sqlite3

from tests.conftest import act, make_person, refuses

from promptbook.director_notes import (
    add_director_note,
    address_director_note,
    open_notes_by_person,
)
from promptbook.productions import Production
from promptbook.rehearsals import schedule_rehearsal


def test_note_lifecycle(db: sqlite3.Connection, show: Production) -> None:
    rehearsal = act(
        schedule_rehearsal,
        db,
        show.id,
        rehearsal_on="2027-02-20",
        starts_at="18:00",
        ends_at="21:00",
        called_by="director",
    )
    person = make_person(db)
    note = act(
        add_director_note,
        db,
        rehearsal.id,
        note="  hold the pause before the letter  ",
        person_id=person.id,
        priority="high",
    )
    assert note.note == "hold the pause before the letter"
    rows = open_notes_by_person(db, show.id)
    assert rows[0]["name"] == "Ada Lovelace"
    assert rows[0]["high_priority"] == 1
    closed = act(address_director_note, db, note.id, addressed_on="2027-02-21")
    assert closed.status == "addressed"
    assert open_notes_by_person(db, show.id) == []
    refuses(
        "director_note_closed",
        address_director_note,
        db,
        note.id,
        addressed_on="2027-02-22",
    )
    refuses("director_note_empty", add_director_note, db, rehearsal.id, note=" ")
