"""Productions: the shows a company is preparing and running.

A production moves planned -> casting -> rehearsing -> tech ->
running -> closed. Opening and closing dates, when both are
set, must be in order. A closed production takes no new
rehearsals.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from promptbook.family import Family, TimestampedRecord
from promptbook.reporting import grouped_count
from promptbook.store import Conn, query_dicts
from promptbook.timeutil import parse_window
from promptbook.transitions import status_setter
from promptbook.validation import FieldSpec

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


create_production = _PRODUCTIONS.creator(
    _SPECS, "code", "title",
    defaults={"status": "planned"},
    dates=("opens_on", "closes_on"),
    window=("opens_on", "closes_on", "production_dates_inverted",
            "closes_on must not precede opens_on"),
    unique_field="code")
# fmt: on


# fmt: off
set_production_status = status_setter(
    "productions", "production", get_production, STATUSES, _TRANSITIONS)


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
    return grouped_count(conn, "productions", "status", "productions")
# fmt: on


def run_window(conn: Conn, production_id: int, *, as_of: str) -> dict[str, Any]:
    """Run length and opening countdown for one production.

    A production without both dates reports ``None`` lengths
    rather than inventing a run, and the countdown goes
    negative once opening night has passed so callers can
    tell "opens in" from "opened ago" without a second query.
    """
    show = get_production(conn, production_id)
    row = query_dicts(
        conn,
        """
        SELECT CAST(julianday(?) - julianday(?) AS INTEGER)
                   AS days_to_opening,
               CAST(julianday(?) - julianday(?) AS INTEGER)
                   AS run_days
        """,
        (show.opens_on, as_of, show.closes_on, show.opens_on),
    )[0]
    return {
        "production_id": show.id,
        "code": show.code,
        "status": show.status,
        "opens_on": show.opens_on,
        "closes_on": show.closes_on,
        "days_to_opening": row["days_to_opening"],
        "run_days": None if row["run_days"] is None else int(row["run_days"]) + 1,
        "has_opened": bool(show.opens_on and show.opens_on <= as_of),
        "has_closed": bool(show.closes_on and show.closes_on < as_of),
    }
