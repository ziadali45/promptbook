"""Pit musician engagements and calls."""

from __future__ import annotations

import sqlite3

from conftest import act, make_person, make_production
from promptbook.musicians import (
    MusicianEngagement,
    engage_musician,
    get_engagement,
    list_engagements,
    set_engagement_status,
    update_engagement,
)


def _violinist(conn: sqlite3.Connection) -> MusicianEngagement:
    player = make_person(conn, code="PER-VIOLIN", name="Vera Violin", kind="musician")
    hamlet = make_production(conn)
    return act(
        engage_musician,
        conn,
        code="ENG-VIOLIN-1",
        person_id=player.id,
        production_id=hamlet.id,
        instrument="violin",
        chair_number=1,
        fee_cents=240000,
        starts_on="2027-03-01",
        ends_on="2027-03-20",
    )


def test_engagement_confirmation(db: sqlite3.Connection) -> None:
    violin_chair = _violinist(db)
    assert violin_chair.status == "offered"
    assert violin_chair.outstanding_cents == 240000
    confirmed = act(set_engagement_status, db, violin_chair.id, status="confirmed")
    assert confirmed.status == "confirmed"
    assert get_engagement(db, violin_chair.id).instrument == "violin"
    assert list_engagements(db, status="confirmed").total == 1
    renamed = act(update_engagement, db, violin_chair.id, instrument="violin")
    assert renamed.chair_number == 1
