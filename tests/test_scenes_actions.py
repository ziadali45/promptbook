"""Scenes breakdown and action item lifecycle."""

from __future__ import annotations

import sqlite3

from conftest import act, make_person, raises_code
from promptbook.action_items import create_item, overdue_items, set_item_status
from promptbook.productions import Production
from promptbook.scenes import create_scene, scene_breakdown, set_scene_status


def test_scene_breakdown_cumulative(db: sqlite3.Connection, production: Production) -> None:
    act(
        create_scene,
        db,
        production.id,
        act_number=1,
        scene_number=2,
        title="Battlements",
        estimated_minutes=12,
    )
    first = act(
        create_scene,
        db,
        production.id,
        act_number=1,
        scene_number=1,
        title="Elsinore",
        estimated_minutes=8,
    )
    rows = scene_breakdown(db, production.id)
    assert [row["scene_number"] for row in rows] == [1, 2]
    assert rows[-1]["cumulative_minutes"] == 20
    with raises_code("scene_exists"):
        act(create_scene, db, production.id, act_number=1, scene_number=1)
    staged = act(set_scene_status, db, first.id, status="rehearsing")
    assert staged.status == "rehearsing"


def test_action_item_lifecycle(db: sqlite3.Connection, production: Production) -> None:
    owner = make_person(db)
    item = act(
        create_item,
        db,
        production.id,
        title="Fix the trap door",
        owner_id=owner.id,
        priority="urgent",
        due_on="2027-02-03",
        category="safety",
    )
    assert item.status == "open"
    overdue = overdue_items(db, production.id, as_of="2027-02-05")
    assert overdue[0]["owner_name"] == "Ada Lovelace"
    with raises_code("completed_on_required"):
        act(set_item_status, db, item.id, status="done")
    done = act(set_item_status, db, item.id, status="done", completed_on="2027-02-04")
    assert done.completed_on == "2027-02-04"
    assert overdue_items(db, production.id, as_of="2027-02-05") == []
    reopened = act(set_item_status, db, item.id, status="open")
    assert reopened.completed_on is None
