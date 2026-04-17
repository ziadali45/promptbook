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
    cast_production, cast_performance = make_performance(db)
    role = make_role(db, cast_production)
    cover = make_person(db, code="PER-COVER", name="Cover Actor")
    change = act(
        announce_cast_change,
        db,
        cast_performance,
        role.id,
        cover.id,
        announced_on="2027-03-01",
        reason="principal ill",
    )
    assert change.status == "announced"
    assert len(list_cast_changes(db, cast_performance).items) == 1
    rows = cover_appearances(db, cast_production)
    assert rows[0]["name"] == "Cover Actor"
    assert rows[0]["appearances"] == 1
    refuses(
        "cast_change_exists",
        announce_cast_change,
        db,
        cast_performance,
        role.id,
        cover.id,
        announced_on="2027-03-01",
    )


def test_settle_withdrawn_frees_role(db: sqlite3.Connection) -> None:
    from promptbook.cast_changes import settle_cast_change

    cast_production, cast_performance = make_performance(db)
    role = make_role(db, cast_production)
    cover = make_person(db, code="PER-COVER", name="Cover Actor")
    change = act(
        announce_cast_change,
        db,
        cast_performance,
        role.id,
        cover.id,
        announced_on="2027-03-01",
    )
    settled = act(settle_cast_change, db, change.id, played=False)
    assert settled.status == "withdrawn"
    refuses("cast_change_settled", settle_cast_change, db, change.id, played=True)
    again = act(
        announce_cast_change,
        db,
        cast_performance,
        role.id,
        cover.id,
        announced_on="2027-03-01",
    )
    assert act(settle_cast_change, db, again.id, played=True).status == "played"
