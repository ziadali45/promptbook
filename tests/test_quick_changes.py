"""Quick changes: planning and tight-change summary."""

from __future__ import annotations

import sqlite3

from tests.conftest import act, refuses

from promptbook.people import Person
from promptbook.productions import Production
from promptbook.quick_changes import plan_quick_change, quick_change_summary


def test_quick_change_summary(db: sqlite3.Connection, show: Production, person: Person) -> None:
    act(
        plan_quick_change,
        db,
        show.id,
        person.id,
        from_costume="mourning black",
        to_costume="duelling white",
        scene_ref="5.2",
        allowed_seconds=30,
        dresser="Jo",
    )
    act(
        plan_quick_change,
        db,
        show.id,
        person.id,
        from_costume="duelling white",
        to_costume="ghost shroud",
        scene_ref="5.3",
        allowed_seconds=90,
    )
    refuses(
        "quick_change_same",
        plan_quick_change,
        db,
        show.id,
        person.id,
        from_costume="black",
        to_costume="Black",
    )
    summary = quick_change_summary(db, show.id)
    assert summary["changes"] == 2
    assert summary["tight_changes"] == 1
    assert summary["tightest_seconds"] == 30
    assert summary["unassigned"] == 1
