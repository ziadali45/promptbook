"""Dressing rooms: mirror assignment and room summary."""

from __future__ import annotations

import sqlite3

from tests.conftest import act, make_person, refuses

from promptbook.dressing_rooms import assign_dressing_room, dressing_room_summary
from promptbook.people import Person
from promptbook.productions import Production


def test_dressing_room_summary(db: sqlite3.Connection, show: Production, person: Person) -> None:
    other = make_person(db, code="PER-COVER", name="Cover Actor")
    act(
        assign_dressing_room,
        db,
        show.id,
        person.id,
        room="Room A",
        mirror_number=1,
    )
    act(
        assign_dressing_room,
        db,
        show.id,
        other.id,
        room="Room A",
        mirror_number=2,
    )
    refuses(
        "dressing_room_taken",
        assign_dressing_room,
        db,
        show.id,
        person.id,
        room="Room B",
        mirror_number=1,
    )
    summary = dressing_room_summary(db, show.id)
    assert summary["assigned"] == 2
    assert summary["busiest_room"] == "Room A"
    assert summary["busiest_people"] == 2
    assert summary["without_mirror"] == 0
