"""Director notes: what rehearsal asked to change.

A note belongs to the rehearsal that produced it and,
when it is aimed at one person, to that person. Open
notes are the work list between rehearsals; addressed
notes are the record that the change landed.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from promptbook.errors import conflict, validation
from promptbook.family import Family, TimestampedRecord
from promptbook.people import get_person
from promptbook.rehearsals import get_rehearsal
from promptbook.store import Conn, Stamp, query_dicts
from promptbook.timeutil import parse_date

PRIORITIES = ("low", "normal", "high")
STATUSES = ("open", "addressed", "dropped")


@dataclass(frozen=True)
class DirectorNote(TimestampedRecord):
    rehearsal_id: int
    person_id: int | None
    note: str
    priority: str
    status: str
    addressed_on: str | None
    notes: str


_NOTES = Family("director_notes", DirectorNote, "director_note")
get_director_note = _NOTES.get
list_director_notes = _NOTES.child_lister(
    get_rehearsal, "rehearsal_id", "priority", status_choices=STATUSES
)


def add_director_note(
    conn: Conn,
    rehearsal_id: int,
    *,
    actor: str,
    note: str,
    person_id: int | None = None,
    priority: str = "normal",
    now: Stamp = None,
) -> DirectorNote:
    """Record one note from a rehearsal."""
    get_rehearsal(conn, rehearsal_id)
    if person_id is not None:
        get_person(conn, person_id)
    if not note.strip():
        raise validation("director_note_empty", "note must not be empty")
    if priority not in PRIORITIES:
        raise validation("director_note_priority", "unknown note priority")
    return _NOTES.create(
        conn,
        {
            "rehearsal_id": rehearsal_id,
            "person_id": person_id,
            "note": note.strip(),
            "priority": priority,
            "status": "open",
            "addressed_on": None,
            "notes": "",
        },
        actor,
        now,
    )


def address_director_note(
    conn: Conn,
    note_id: int,
    *,
    actor: str,
    addressed_on: str,
    dropped: bool = False,
    now: Stamp = None,
) -> DirectorNote:
    """Close an open note as addressed or dropped."""
    note = get_director_note(conn, note_id)
    if note.status != "open":
        raise conflict("director_note_closed", "director note is already closed")
    return _NOTES.update(
        conn,
        note_id,
        {
            "status": "dropped" if dropped else "addressed",
            "addressed_on": parse_date("addressed_on", addressed_on).isoformat(),
        },
        actor,
        now,
    )


def open_notes_by_person(conn: Conn, production_id: int) -> list[dict[str, Any]]:
    """Open director notes per person for one production.

    Company-wide notes group under a blank name so the
    total still reconciles with the rehearsal list.
    """
    return query_dicts(
        conn,
        """
        SELECT COALESCE(pe.name, '') AS name,
               COUNT(*) AS open_notes,
               SUM(CASE WHEN n.priority = 'high' THEN 1 ELSE 0 END)
                   AS high_priority,
               MIN(r.rehearsal_on) AS oldest_rehearsal_on
        FROM director_notes n
        JOIN rehearsals r ON r.id = n.rehearsal_id
        LEFT JOIN people pe ON pe.id = n.person_id
        WHERE r.production_id = ? AND n.status = 'open'
        GROUP BY pe.id, pe.name
        ORDER BY high_priority DESC, open_notes DESC, name
        """,
        (production_id,),
    )
