"""Young performer licences and chaperone shifts.

A young performer may only be rostered while a granted
licence covers the shift date, with a named chaperone,
and never past the licence's weekly hours cap.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, timedelta
from typing import Any

from promptbook.errors import conflict
from promptbook.family import Family, TimestampedRecord
from promptbook.people import get_person
from promptbook.productions import get_production
from promptbook.store import Conn, Stamp, mutation, query_dicts
from promptbook.timeutil import parse_date, parse_time
from promptbook.transitions import status_setter
from promptbook.validation import FieldSpec, clean_fields, require_present

LICENCE_STATUSES = ("applied", "granted", "suspended", "expired", "withdrawn")
LICENCE_TRANSITIONS = {
    "applied": ("granted", "withdrawn"),
    "granted": ("suspended", "expired"),
    "suspended": ("granted", "withdrawn"),
    "expired": ("applied",),
    "withdrawn": ("applied",),
}


@dataclass(frozen=True)
class YoungPerformerLicence(TimestampedRecord):
    code: str
    person_id: int
    production_id: int | None
    guardian: str
    issued_on: str | None
    expires_on: str | None
    max_hours_week: int
    status: str
    notes: str


_LICENCES = Family("young_performer_licences", YoungPerformerLicence, "young_performer_licence")
_LICENCE_SPECS: dict[str, FieldSpec] = {
    "code": ("code", 32),
    "guardian": ("optional_text", 160),
    "max_hours_week": ("int", (1, 40, False)),
    "notes": ("optional_text", 500),
}
get_licence = _LICENCES.get
update_licence = _LICENCES.updater(_LICENCE_SPECS, unique_field="code")
list_licences = _LICENCES.lister("code", {"status": LICENCE_STATUSES}, active=False)


def apply_licence(
    conn: Conn,
    *,
    actor: str,
    person_id: int,
    production_id: int | None = None,
    issued_on: str | None = None,
    expires_on: str | None = None,
    now: Stamp = None,
    **values: Any,
) -> YoungPerformerLicence:
    """Apply for a licence for one young performer."""
    cleaned = clean_fields(values, _LICENCE_SPECS, partial=False)
    require_present(cleaned, "young_performer_licence", "code")
    get_person(conn, person_id)
    if production_id is not None:
        get_production(conn, production_id)
    issued = parse_date("issued_on", issued_on) if issued_on else None
    expires = parse_date("expires_on", expires_on) if expires_on else None
    if issued is not None and expires is not None and expires < issued:
        raise conflict("licence_window_invalid", "a licence cannot expire before it is issued")
    row = {
        **cleaned,
        "person_id": person_id,
        "production_id": production_id,
        "issued_on": issued.isoformat() if issued else None,
        "expires_on": expires.isoformat() if expires else None,
        "max_hours_week": cleaned.get("max_hours_week") or 12,
        "status": "applied",
    }
    return _LICENCES.create(conn, row, actor, now, unique_field="code")


def _licence_guard(
    conn: Conn, licence: YoungPerformerLicence, target: str, extra: dict[str, Any]
) -> None:
    if target != "granted":
        return
    missing = [
        label
        for label, value in (
            ("guardian", licence.guardian),
            ("issued_on", licence.issued_on),
            ("expires_on", licence.expires_on),
        )
        if not value
    ]
    if missing:
        raise conflict(
            "licence_incomplete",
            f"granting needs {', '.join(missing)} recorded first",
        )


set_licence_status = status_setter(
    "young_performer_licences",
    "young_performer_licence",
    get_licence,
    LICENCE_STATUSES,
    LICENCE_TRANSITIONS,
    guard=_licence_guard,
)

SHIFT_STATUSES = ("rostered", "confirmed", "completed", "cancelled")
SHIFT_TRANSITIONS = {
    "rostered": ("confirmed", "cancelled"),
    "confirmed": ("completed", "cancelled"),
    "completed": (),
    "cancelled": ("rostered",),
}


@dataclass(frozen=True)
class ChaperoneShift(TimestampedRecord):
    licence_id: int
    chaperone_id: int | None
    shift_on: str
    starts_at: str
    ends_at: str
    venue: str
    status: str
    notes: str


_SHIFTS = Family("chaperone_shifts", ChaperoneShift, "chaperone_shift")
_SHIFT_SPECS: dict[str, FieldSpec] = {
    "venue": ("optional_text", 160),
    "notes": ("optional_text", 500),
}
get_shift = _SHIFTS.get
update_shift = _SHIFTS.updater(_SHIFT_SPECS)
list_shifts = _SHIFTS.child_lister(get_licence, "licence_id", "shift_on", SHIFT_STATUSES)


def _minutes(starts_at: str, ends_at: str) -> int:
    start_h, start_m = (int(part) for part in starts_at.split(":"))
    end_h, end_m = (int(part) for part in ends_at.split(":"))
    return (end_h * 60 + end_m) - (start_h * 60 + start_m)


def _week_minutes(conn: Conn, licence_id: int, shift_day: date) -> int:
    monday = shift_day - timedelta(days=shift_day.weekday())
    sunday = monday + timedelta(days=6)
    rows = query_dicts(
        conn,
        """
        SELECT starts_at, ends_at FROM chaperone_shifts
        WHERE licence_id = ? AND status != 'cancelled'
          AND shift_on BETWEEN ? AND ?
        """,
        (licence_id, monday.isoformat(), sunday.isoformat()),
    )
    return sum(_minutes(str(row["starts_at"]), str(row["ends_at"])) for row in rows)


def roster_shift(
    conn: Conn,
    licence_id: int,
    *,
    actor: str,
    shift_on: str,
    starts_at: str,
    ends_at: str,
    chaperone_id: int | None = None,
    now: Stamp = None,
    **values: Any,
) -> ChaperoneShift:
    """Roster a chaperoned shift inside the licence terms."""
    cleaned = clean_fields(values, _SHIFT_SPECS, partial=False)
    day = parse_date("shift_on", shift_on)
    start = parse_time("starts_at", starts_at)
    finish = parse_time("ends_at", ends_at)
    if _minutes(start, finish) <= 0:
        raise conflict("shift_window_invalid", "a shift must end after it starts")
    with mutation(conn, actor, now):
        licence = get_licence(conn, licence_id)
        if licence.status != "granted":
            raise conflict("licence_not_granted", "only a granted licence rosters")
        if licence.issued_on and day.isoformat() < licence.issued_on:
            raise conflict("shift_before_licence", "shift precedes the licence")
        if licence.expires_on and day.isoformat() > licence.expires_on:
            raise conflict("shift_after_licence", "shift falls after licence expiry")
        if chaperone_id is not None:
            get_person(conn, chaperone_id)
            if chaperone_id == licence.person_id:
                raise conflict("chaperone_is_performer", "performer cannot self-chaperone")
        clash = query_dicts(
            conn,
            """
            SELECT id FROM chaperone_shifts
            WHERE licence_id = ? AND shift_on = ?
              AND status != 'cancelled'
              AND starts_at < ? AND ends_at > ?
            """,
            (licence_id, day.isoformat(), finish, start),
        )
        if clash:
            raise conflict("shift_overlap", "the performer is already rostered then")
        week_after = _week_minutes(conn, licence_id, day) + _minutes(start, finish)
        if week_after > licence.max_hours_week * 60:
            raise conflict("licence_hours_cap", "week would pass the hours cap")
        row = {
            **cleaned,
            "licence_id": licence_id,
            "chaperone_id": chaperone_id,
            "shift_on": day.isoformat(),
            "starts_at": start,
            "ends_at": finish,
            "status": "rostered",
        }
        return _SHIFTS.create(conn, row, actor, now)


set_shift_status = status_setter(
    "chaperone_shifts",
    "chaperone_shift",
    get_shift,
    SHIFT_STATUSES,
    SHIFT_TRANSITIONS,
)


def licences_expiring(conn: Conn, *, as_of: str) -> list[dict[str, Any]]:
    """Granted licences expiring within forty-five days."""
    day = parse_date("as_of", as_of).isoformat()
    return query_dicts(
        conn,
        """
        SELECT l.id AS licence_id, l.code, p.name AS performer,
               l.guardian, l.expires_on,
               CAST(julianday(l.expires_on) - julianday(?)
                    AS INTEGER) AS days_left
        FROM young_performer_licences l
        JOIN people p ON p.id = l.person_id
        WHERE l.status = 'granted' AND l.expires_on IS NOT NULL
          AND l.expires_on <= date(?, '+45 days')
        ORDER BY l.expires_on, l.code
        """,
        (day, day),
    )


def unchaperoned_shifts(conn: Conn, *, as_of: str) -> list[dict[str, Any]]:
    """Future rostered shifts with no chaperone named."""
    day = parse_date("as_of", as_of).isoformat()
    return query_dicts(
        conn,
        """
        SELECT s.id AS shift_id, l.code AS licence_code,
               p.name AS performer, s.shift_on, s.starts_at,
               s.venue, s.status
        FROM chaperone_shifts s
        JOIN young_performer_licences l ON l.id = s.licence_id
        JOIN people p ON p.id = l.person_id
        WHERE s.chaperone_id IS NULL AND s.shift_on >= ?
          AND s.status IN ('rostered', 'confirmed')
        ORDER BY s.shift_on, s.starts_at, l.code
        """,
        (day,),
    )


def licence_hours(conn: Conn, *, since: str, until: str) -> list[dict[str, Any]]:
    """Rostered minutes per licence in a window."""
    start = parse_date("since", since).isoformat()
    finish = parse_date("until", until).isoformat()
    rows = query_dicts(
        conn,
        """
        SELECT l.id AS licence_id, l.code, p.name AS performer,
               l.max_hours_week, s.starts_at, s.ends_at
        FROM young_performer_licences l
        JOIN people p ON p.id = l.person_id
        LEFT JOIN chaperone_shifts s
          ON s.licence_id = l.id AND s.status != 'cancelled'
         AND s.shift_on BETWEEN ? AND ?
        ORDER BY l.code, s.shift_on
        """,
        (start, finish),
    )
    totals: dict[int, dict[str, Any]] = {}
    for row in rows:
        entry = totals.setdefault(
            int(row["licence_id"]),
            {
                "licence_id": row["licence_id"],
                "code": row["code"],
                "performer": row["performer"],
                "max_hours_week": row["max_hours_week"],
                "shifts": 0,
                "minutes": 0,
            },
        )
        if row["starts_at"] is not None:
            entry["shifts"] += 1
            entry["minutes"] += _minutes(str(row["starts_at"]), str(row["ends_at"]))
    return sorted(totals.values(), key=lambda item: str(item["code"]))
