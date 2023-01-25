"""Productions: the shows a company is preparing and running.

A production moves planned -> casting -> rehearsing -> tech ->
running -> closed. Opening and closing dates, when both are
set, must be in order. A closed production takes no new
rehearsals.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from promptbook.errors import conflict
from promptbook.record import Conn, Family, Stamp, TimestampedRecord
from promptbook.store import audit_event, mutation, query_dicts, update_row
from promptbook.timeutil import parse_date, parse_window
from promptbook.validation import FieldSpec, clean_fields, require_present

STATUSES = ("planned", "casting", "rehearsing", "tech", "running", "closed")
_TRANSITIONS = {
    "planned": ("casting", "closed"),
    "casting": ("rehearsing", "closed"),
    "rehearsing": ("tech", "closed"),
    "tech": ("running", "closed"),
    "running": ("closed",),
    "closed": (),
}


@dataclass(frozen=True)
class Production(TimestampedRecord):
    code: str
    title: str
    playwright: str
    status: str
    opens_on: str | None
    closes_on: str | None
    notes: str
    active: int


_PRODUCTIONS = Family("productions", Production, "production")
_SPECS: dict[str, FieldSpec] = {
    "code": ("code", 32),
    "title": ("text", 160),
    "playwright": ("optional_text", 120),
    "notes": ("optional_text", 500),
}

# fmt: off
get_production = _PRODUCTIONS.get
list_productions = _PRODUCTIONS.lister("code", "status", STATUSES)
update_production = _PRODUCTIONS.updater(_SPECS,
                                        unique_field="code")
set_production_active = _PRODUCTIONS.active


def create_production(conn: Conn, *, actor: str,
                      opens_on: str | None = None,
                      closes_on: str | None = None,
                      now: Stamp = None,
                      **values: Any) -> Production:
    cleaned = clean_fields(values, _SPECS, partial=False)
    require_present(cleaned, "production", "code", "title")
    opens = (parse_date("opens_on", opens_on).isoformat()
             if opens_on else None)
    closes = (parse_date("closes_on", closes_on).isoformat()
              if closes_on else None)
    if opens and closes and closes < opens:
        raise conflict("production_dates_inverted",
                       "closes_on must not precede opens_on")
    row = {**cleaned, "status": "planned", "opens_on": opens,
           "closes_on": closes, "active": 1}
    return _PRODUCTIONS.create(conn, row, actor, now,
                               unique_field="code")
# fmt: on


# fmt: off
def set_production_status(conn: Conn, production_id: int, *,
                          actor: str, status: str,
                          now: Stamp = None) -> Production:
    production = get_production(conn, production_id)
    if status not in STATUSES:
        raise conflict("production_status_invalid",
                       f"unknown production status {status}")
    if status not in _TRANSITIONS[production.status]:
        raise conflict(
            "production_transition_invalid",
            f"production cannot move {production.status}"
            f" to {status}")
    with mutation(conn, actor, now) as (_actor, stamp):
        update_row(conn, "productions", production_id,
                   {"status": status, "updated_at": stamp})
        audit_event(conn, _actor, stamp, "production.status",
                    "production", production_id, status)
    return get_production(conn, production_id)


def opening_between(conn: Conn, *, since: str,
                    until: str) -> list[dict[str, Any]]:
    parse_window(since, until)
    return query_dicts(conn, """
        SELECT id AS production_id, code, title, status, opens_on,
               closes_on
        FROM productions
        WHERE active = 1 AND opens_on BETWEEN ? AND ?
        ORDER BY opens_on, code""", (since, until))


def status_summary(conn: Conn) -> list[dict[str, Any]]:
    return query_dicts(conn, """
        SELECT status, COUNT(*) AS productions
        FROM productions WHERE active = 1
        GROUP BY status ORDER BY productions DESC, status""")
# fmt: on
