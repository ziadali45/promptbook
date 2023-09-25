"""Front of house: ushers, incidents, lost property, merchandise."""

from __future__ import annotations

import sqlite3

from conftest import CliRunner, act, make_performance, make_person, raises_code
from promptbook.front_house import (
    create_incident,
    create_lost_property,
    create_merchandise,
    create_shift,
    get_merchandise,
    merch_summary,
    open_incidents,
    sell_merchandise,
    set_lost_property_status,
    stale_lost_property,
)


def test_usher_shift_overlap(db: sqlite3.Connection) -> None:
    _production_id, performance_id = make_performance(db)
    person = make_person(db)
    act(
        create_shift,
        db,
        performance_id,
        person_id=person.id,
        starts_at="18:30",
        ends_at="22:30",
        role="lead",
    )
    with raises_code("shift_overlap"):
        act(
            create_shift,
            db,
            performance_id,
            person_id=person.id,
            starts_at="19:00",
            ends_at="20:00",
        )
    with raises_code("shift_times_inverted"):
        act(
            create_shift,
            db,
            performance_id,
            person_id=person.id,
            starts_at="23:00",
            ends_at="22:00",
        )
