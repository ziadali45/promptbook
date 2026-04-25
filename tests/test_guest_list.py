"""Guest list: door arrivals and no-show seats."""

from __future__ import annotations

import sqlite3

from tests.conftest import act, make_performance, refuses

from promptbook.guest_list import add_guest, guest_list_summary, mark_guest_arrived


def test_guest_list_summary(db: sqlite3.Connection) -> None:
    _, guest_performance = make_performance(db)
    first = act(
        add_guest,
        db,
        guest_performance,
        guest_name="Maya Chen",
        host="director",
        seats=2,
    )
    second = act(
        add_guest,
        db,
        guest_performance,
        guest_name="Omar Farouk",
        host="producer",
        seats=1,
    )
    refuses(
        "guest_already_listed",
        add_guest,
        db,
        guest_performance,
        guest_name="maya chen",
    )
    act(mark_guest_arrived, db, first.id, arrived=True)
    act(mark_guest_arrived, db, second.id, arrived=False)
    summary = guest_list_summary(db, guest_performance)
    assert summary["parties"] == 2
    assert summary["seats_held"] == 3
    assert summary["arrived_seats"] == 2
    assert summary["no_show_seats"] == 1
    assert summary["hosts"] == 2
