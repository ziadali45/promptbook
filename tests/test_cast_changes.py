"""Cast change register: announcements and cover go-ons."""

from __future__ import annotations

import sqlite3

from tests.conftest import act, make_performance, make_person, make_role, refuses

from promptbook.cast_changes import (
    announce_cast_change,
    cover_appearances,
    list_cast_changes,
)


def test_announce_and_cover_summary(db: sqlite3.Connection) -> None:
    production_id, performance_id = make_performance(db)
    role = make_role(db, production_id)
    cover = make_person(db, code="PER-COVER", name="Cover Actor")
    change = act(
        announce_cast_change,
        db,
        performance_id,
        role.id,
        cover.id,
        announced_on="2027-03-01",
        reason="principal ill",
    )
    assert change.status == "announced"
    assert len(list_cast_changes(db, performance_id).items) == 1
    rows = cover_appearances(db, production_id)
    assert rows[0]["name"] == "Cover Actor"
    assert rows[0]["appearances"] == 1
    refuses(
        "cast_change_exists",
        announce_cast_change,
        db,
        performance_id,
        role.id,
        cover.id,
        announced_on="2027-03-01",
    )
