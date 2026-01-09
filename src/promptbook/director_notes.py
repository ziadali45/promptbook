"""Director notes: what rehearsal asked to change.

A note belongs to the rehearsal that produced it and,
when it is aimed at one person, to that person. Open
notes are the work list between rehearsals; addressed
notes are the record that the change landed.
"""

from __future__ import annotations

from dataclasses import dataclass

from promptbook.family import Family, TimestampedRecord
from promptbook.rehearsals import get_rehearsal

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
