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
from promptbook.family import Family, TimestampedRecord
from promptbook.production_reports import opening_between, status_summary
from promptbook.store import Conn, Stamp, query_dicts
from promptbook.transitions import status_setter
from promptbook.validation import FieldSpec

__all__ = ["opening_between", "status_summary"]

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


def clone_production(
    conn: Conn,
    production_id: int,
    *,
    actor: str,
    code: str,
    opens_on: str | None = None,
    closes_on: str | None = None,
    now: Stamp = None,
) -> Production:
    """Revive a production under a new code as a fresh plan.

    Title and playwright carry over; status, dates, and
    notes do not, because a revival is a new run with its
    own casting and schedule, not a continuation.
    """
    source = get_production(conn, production_id)
    return create_production(
        conn,
        actor=actor,
        now=now,
        code=code,
        title=source.title,
        playwright=source.playwright,
        opens_on=opens_on,
        closes_on=closes_on,
    )


def closing_soon(conn: Conn, *, as_of: str, within_days: int = 14) -> list[dict[str, Any]]:
    """Running productions closing inside the given horizon."""
    if within_days < 0:
        raise conflict("within_days_negative", "within_days must not be negative")
    return query_dicts(
        conn,
        """
        SELECT id AS production_id, code, title, status, closes_on,
               CAST(julianday(closes_on) - julianday(?) AS INTEGER)
                   AS days_left
        FROM productions
        WHERE active = 1 AND status = 'running'
          AND closes_on IS NOT NULL
          AND closes_on >= ?
          AND julianday(closes_on) - julianday(?) <= ?
        ORDER BY closes_on, code
        """,
        (as_of, as_of, as_of, within_days),
    )


def production_timeline(conn: Conn, production_id: int) -> list[dict[str, Any]]:
    """Milestones, rehearsals, and performances in date order.

    One merged view is what a production meeting reads;
    each row keeps its kind so a milestone due the same
    day as a performance is not mistaken for the show.
    """
    get_production(conn, production_id)
    return query_dicts(
        conn,
        """
        SELECT kind, on_date, label, detail FROM (
            SELECT 'milestone' AS kind, due_on AS on_date,
                   name AS label, status AS detail
            FROM milestones WHERE production_id = ?
            UNION ALL
            SELECT 'rehearsal', rehearsal_on, focus, venue
            FROM rehearsals WHERE production_id = ?
            UNION ALL
            SELECT 'performance', performance_on, starts_at, status
            FROM performances WHERE production_id = ?
        )
        ORDER BY on_date, kind, label
        """,
        (production_id, production_id, production_id),
    )


def playwright_summary(conn: Conn) -> list[dict[str, Any]]:
    """Productions per playwright, with run status mix.

    Blank playwrights group under an empty name rather
    than disappearing, so devised work is still counted.
    """
    return query_dicts(
        conn,
        """
        SELECT playwright, COUNT(*) AS productions,
               SUM(status = 'running') AS running,
               SUM(status = 'closed') AS closed,
               MIN(opens_on) AS first_opening,
               MAX(closes_on) AS last_closing
        FROM productions
        WHERE active = 1
        GROUP BY playwright
        ORDER BY productions DESC, playwright
        """,
    )


def overlapping_productions(conn: Conn) -> list[dict[str, Any]]:
    """Active productions whose runs overlap in the season.

    Overlap is not an error — repertory companies run
    shows in rotation — but casting and venue planning
    need the pairs named explicitly.
    """
    return query_dicts(
        conn,
        """
        SELECT a.code AS first_code, b.code AS second_code,
               a.opens_on AS first_opens, a.closes_on AS first_closes,
               b.opens_on AS second_opens, b.closes_on AS second_closes
        FROM productions a
        JOIN productions b ON b.id > a.id
          AND a.opens_on IS NOT NULL AND a.closes_on IS NOT NULL
          AND b.opens_on IS NOT NULL AND b.closes_on IS NOT NULL
          AND a.opens_on <= b.closes_on AND b.opens_on <= a.closes_on
        WHERE a.active = 1 AND b.active = 1
          AND a.status != 'closed' AND b.status != 'closed'
        ORDER BY a.opens_on, b.opens_on
        """,
    )


def close_blockers(conn: Conn, production_id: int, *, as_of: str) -> dict[str, Any]:
    """What still prevents a production from closing cleanly.

    Future performances, open action items, and unpaid
    production bills each block a tidy close; the counts
    name the work instead of a bare refusal.
    """
    show = get_production(conn, production_id)
    row = conn.execute(
        """
        SELECT
          (SELECT COUNT(*) FROM performances
           WHERE production_id = ? AND performance_on >= ?
             AND status NOT IN ('cancelled', 'completed'))
              AS future_performances,
          (SELECT COUNT(*) FROM action_items
           WHERE production_id = ?
             AND status IN ('open', 'in_progress', 'blocked'))
              AS open_actions,
          (SELECT COUNT(*) FROM bills
           WHERE production_id = ?
             AND status IN ('received', 'approved', 'part_paid'))
              AS unpaid_bills
        """,
        (production_id, as_of, production_id, production_id),
    ).fetchone()
    blockers = {
        "future_performances": int(row[0]),
        "open_actions": int(row[1]),
        "unpaid_bills": int(row[2]),
    }
    return {
        "production_id": show.id,
        "code": show.code,
        **blockers,
        "can_close": not any(blockers.values()),
    }


def revival_candidates(conn: Conn, *, min_gross_cents: int = 0) -> list[dict[str, Any]]:
    """Closed productions whose gross argues for a revival."""
    return query_dicts(
        conn,
        """
        SELECT p.id AS production_id, p.code, p.title,
               p.opens_on, p.closes_on,
               COUNT(DISTINCT pf.id) AS performances,
               COALESCE(SUM(s.total_cents), 0) AS gross_cents
        FROM productions p
        LEFT JOIN performances pf ON pf.production_id = p.id
        LEFT JOIN ticket_sales s ON s.performance_id = pf.id
          AND s.status = 'confirmed'
        WHERE p.active = 1 AND p.status = 'closed'
        GROUP BY p.id, p.code, p.title, p.opens_on, p.closes_on
        HAVING gross_cents >= ?
        ORDER BY gross_cents DESC, p.code
        """,
        (min_gross_cents,),
    )


def openings_by_week(conn: Conn) -> list[dict[str, Any]]:
    """Opening nights grouped by week across the season."""
    return query_dicts(
        conn,
        """
        SELECT date(opens_on, 'weekday 0', '-6 days') AS week_starting,
               COUNT(*) AS openings,
               GROUP_CONCAT(code, ', ') AS production_codes
        FROM productions
        WHERE active = 1 AND opens_on IS NOT NULL
        GROUP BY week_starting
        ORDER BY week_starting
        """,
    )
