"""Box office floats: cash counted after the house closes.

Each performance gets one count: the opening float,
the cash takings the till claims, and what was
actually in the drawer. The variance is where cash
handling problems show up first.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from promptbook.analytics_common import count_status
from promptbook.errors import conflict
from promptbook.family import Family, TimestampedRecord
from promptbook.performances import get_performance
from promptbook.store import Conn, Stamp, query_dicts
from promptbook.timeutil import parse_date
from promptbook.validation import clean_value

STATUSES = ("counted", "reconciled", "disputed")


@dataclass(frozen=True)
class BoxOfficeFloat(TimestampedRecord):
    performance_id: int
    opening_float_cents: int
    cash_takings_cents: int
    counted_cents: int
    counted_by: str
    counted_on: str
    status: str
    notes: str


_FLOATS = Family("box_office_floats", BoxOfficeFloat, "box_office_float")
get_box_float = _FLOATS.get
list_box_floats = _FLOATS.child_lister(
    get_performance, "performance_id", "counted_on", status_choices=STATUSES
)

_MONEY = ("money_cents", (0, 2_000_000_000, True))


def _cents(field: str, value: Any) -> int:
    return int(clean_value(field, value, _MONEY))


def count_box_float(
    conn: Conn,
    performance_id: int,
    *,
    actor: str,
    opening_float_cents: Any,
    cash_takings_cents: Any,
    counted_cents: Any,
    counted_on: str,
    counted_by: str = "",
    now: Stamp = None,
) -> BoxOfficeFloat:
    """Record the drawer count for one performance, once."""
    get_performance(conn, performance_id)
    existing = conn.execute(
        "SELECT id FROM box_office_floats WHERE performance_id = ?",
        (performance_id,),
    ).fetchone()
    if existing is not None:
        raise conflict("box_float_exists", "this performance already has a float count")
    return _FLOATS.create(
        conn,
        {
            "performance_id": performance_id,
            "opening_float_cents": _cents("opening_float_cents", opening_float_cents),
            "cash_takings_cents": _cents("cash_takings_cents", cash_takings_cents),
            "counted_cents": _cents("counted_cents", counted_cents),
            "counted_by": counted_by.strip() or actor,
            "counted_on": parse_date("counted_on", counted_on).isoformat(),
            "status": "counted",
        },
        actor,
        now,
    )


def float_variance(conn: Conn, production_id: int) -> dict[str, Any]:
    """Drawer variance across a production's counted floats.

    Expected cash is opening float plus cash takings;
    counted minus expected, summed with sign, separates
    a drawer that leaks from one that merely miscounts.
    """
    float_rows = query_dicts(
        conn,
        """
        SELECT f.opening_float_cents, f.cash_takings_cents,
               f.counted_cents, f.status
        FROM box_office_floats f
        JOIN performances p ON p.id = f.performance_id
        WHERE p.production_id = ?
        """,
        (production_id,),
    )
    variances = [
        int(row["counted_cents"]) - int(row["opening_float_cents"]) - int(row["cash_takings_cents"])
        for row in float_rows
    ]
    return {
        "production_id": production_id,
        "counts": len(float_rows),
        "exact_counts": sum(1 for variance in variances if variance == 0),
        "short_counts": sum(1 for variance in variances if variance < 0),
        "over_counts": sum(1 for variance in variances if variance > 0),
        "net_variance_cents": sum(variances),
        "worst_shortfall_cents": min(variances) if variances else 0,
        "disputed": count_status(float_rows, "disputed"),
    }
