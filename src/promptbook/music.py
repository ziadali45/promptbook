"""Music works and royalty-bearing usages.

Each work carries a royalty rate in basis points of the
gross taken when it is used; a usage records the gross
and the royalty it earns, computed once at record time.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from promptbook.errors import conflict
from promptbook.family import Family, TimestampedRecord
from promptbook.performances import get_performance
from promptbook.productions import get_production
from promptbook.store import Conn, Stamp, mutation, query_dicts
from promptbook.timeutil import as_of_day, parse_date
from promptbook.transitions import status_setter
from promptbook.validation import FieldSpec, clean_fields, require_present


@dataclass(frozen=True)
class MusicWork(TimestampedRecord):
    code: str
    title: str
    composer: str
    publisher: str
    royalty_bp: int
    duration_minutes: int
    active: int
    notes: str


_WORKS = Family("music_works", MusicWork, "music_work")
_WORK_SPECS: dict[str, FieldSpec] = {
    "code": ("code", 32),
    "title": ("text", 200),
    "composer": ("text", 160),
    "publisher": ("optional_text", 160),
    "royalty_bp": ("int", (0, 10000, False)),
    "duration_minutes": ("int", (0, 10000, False)),
    "notes": ("optional_text", 500),
}
get_work = _WORKS.get
update_work = _WORKS.updater(_WORK_SPECS, unique_field="code")
list_works = _WORKS.lister("code")
set_work_active = _WORKS.active
create_work = _WORKS.creator(
    _WORK_SPECS, "code", "title", "composer",
    defaults={"royalty_bp": 0, "duration_minutes": 0},
    unique_field="code",
)

USAGE_STATUSES = ("planned", "reported", "invoiced", "paid", "waived")
USAGE_TRANSITIONS = {
    "planned": ("reported", "waived"),
    "reported": ("invoiced", "waived"),
    "invoiced": ("paid",),
    "paid": (),
    "waived": ("planned",),
}


@dataclass(frozen=True)
class MusicUsage(TimestampedRecord):
    work_id: int
    production_id: int
    performance_id: int | None
    used_on: str
    gross_cents: int
    royalty_cents: int
    status: str
    notes: str


_USAGES = Family("music_usages", MusicUsage, "music_usage")
_USAGE_SPECS: dict[str, FieldSpec] = {
    "gross_cents": ("money_cents", (0, 10_000_000_000, False)),
    "notes": ("optional_text", 500),
}
get_usage = _USAGES.get
update_usage = _USAGES.updater(_USAGE_SPECS)
list_usages = _USAGES.child_lister(get_work, "work_id", "used_on", USAGE_STATUSES)


def royalty_for(gross_cents: int, royalty_bp: int) -> int:
    """Royalty earned on a gross, floored to whole cents."""
    return (gross_cents * royalty_bp) // 10000


def record_usage(
    conn: Conn,
    work_id: int,
    *,
    actor: str,
    production_id: int,
    used_on: str,
    performance_id: int | None = None,
    now: Stamp = None,
    **values: Any,
) -> MusicUsage:
    """Record a use of a work and the royalty it earns."""
    usage_values = clean_fields(values, _USAGE_SPECS, partial=False)
    used_day = parse_date("used_on", used_on).isoformat()
    gross = usage_values.get("gross_cents") or 0
    with mutation(conn, actor, now):
        work = get_work(conn, work_id)
        get_production(conn, production_id)
        if performance_id is not None:
            performance = get_performance(conn, performance_id)
            if performance.production_id != production_id:
                raise conflict(
                    "usage_performance_mismatch",
                    "the performance belongs to another production",
                )
        if not work.active:
            raise conflict("music_work_inactive", f"work {work.code} is inactive")
        usage_row = {
            **usage_values,
            "work_id": work_id,
            "production_id": production_id,
            "performance_id": performance_id,
            "used_on": used_day,
            "gross_cents": gross,
            "royalty_cents": royalty_for(gross, work.royalty_bp),
            "status": "planned",
        }
        return _USAGES.create(conn, usage_row, actor, now)


def _usage_guard(conn: Conn, usage: MusicUsage, target: str, extra: dict[str, Any]) -> None:
    if target == "invoiced" and usage.royalty_cents <= 0:
        raise conflict(
            "usage_no_royalty", "a usage with no royalty cannot be invoiced"
        )


set_usage_status = status_setter(
    "music_usages", "music_usage", get_usage, USAGE_STATUSES, USAGE_TRANSITIONS,
    guard=_usage_guard,
)


def royalties_by_production(conn: Conn) -> list[dict[str, Any]]:
    """Gross and royalty totals per production."""
    return query_dicts(
        conn,
        """
        SELECT p.id AS production_id, p.code AS production_code,
               COUNT(u.id) AS usages,
               COALESCE(SUM(u.gross_cents), 0) AS gross_cents,
               COALESCE(SUM(u.royalty_cents), 0) AS royalty_cents,
               COALESCE(SUM(CASE WHEN u.status = 'paid'
                            THEN u.royalty_cents ELSE 0 END), 0)
                   AS paid_cents
        FROM productions p
        JOIN music_usages u ON u.production_id = p.id
        WHERE u.status != 'waived'
        GROUP BY p.id, p.code
        ORDER BY royalty_cents DESC, p.code
        """,
    )


def unpaid_royalties(conn: Conn, *, as_of: str) -> list[dict[str, Any]]:
    """Reported or invoiced royalties still unpaid."""
    royalty_day = as_of_day(as_of)
    return query_dicts(
        conn,
        """
        SELECT u.id AS usage_id, w.code AS work_code, w.title,
               w.composer, u.used_on, u.royalty_cents, u.status,
               CAST(julianday(?) - julianday(u.used_on)
                    AS INTEGER) AS days_waiting
        FROM music_usages u
        JOIN music_works w ON w.id = u.work_id
        WHERE u.status IN ('reported', 'invoiced')
          AND u.used_on <= ?
        ORDER BY u.used_on, w.code, u.id
        """,
        (royalty_day, royalty_day),
    )
