"""Fight calls: safety guards and combat summary."""

from __future__ import annotations

import sqlite3

from tests.conftest import act, refuses

from promptbook.fight_calls import (
    complete_fight_call,
    fight_call_summary,
    schedule_fight_call,
)
from promptbook.productions import Production
from promptbook.rehearsals import schedule_rehearsal


def test_fight_call_summary(db: sqlite3.Connection, show: Production) -> None:
    combat_rehearsal = act(
        schedule_rehearsal,
        db,
        show.id,
        rehearsal_on="2027-02-21",
        starts_at="18:00",
        ends_at="21:00",
        called_by="stage manager",
    )
    duel = act(
        schedule_fight_call,
        db,
        combat_rehearsal.id,
        fight_director="armourer",
        participants=6,
        duration_minutes=45,
    )
    refuses("fight_weapons", complete_fight_call, db, duel.id)
    act(complete_fight_call, db, duel.id, weapons_checked=True)
    refuses(
        "fight_call_closed",
        complete_fight_call,
        db,
        duel.id,
        weapons_checked=True,
    )
    summary = fight_call_summary(db, show.id)
    assert summary["completed"] == 1
    assert summary["combat_minutes"] == 45
    assert summary["largest_call"] == 6
    assert summary["completion_bp"] == 10000
