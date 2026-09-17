"""Programme prints: paper programmes per performance.

Print run against distribution is the waste number:
overprinting burns money, underprinting leaves the
house without cast lists on the night.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from promptbook.errors import conflict
from promptbook.family import Family, TimestampedRecord
from promptbook.performances import get_performance
from promptbook.store import Conn, Stamp, query_dicts
from promptbook.timeutil import parse_date
from promptbook.validation import clean_value

STATUSES = ("printed", "distributed", "recycled")


@dataclass(frozen=True)
class ProgrammePrint(TimestampedRecord):
    performance_id: int
    printed_count: int
    distributed_count: int
    unit_cost_cents: int
    printed_on: str
    status: str
    notes: str


_PRINTS = Family("programme_prints", ProgrammePrint, "programme_print")
get_programme_print = _PRINTS.get
list_programme_prints = _PRINTS.child_lister(
    get_performance, "performance_id", "printed_on", status_choices=STATUSES
)

_MONEY = ("money_cents", (0, 2_000_000_000, True))


def record_programme_print(
    conn: Conn,
    performance_id: int,
    *,
    actor: str,
    printed_count: int,
    printed_on: str,
    distributed_count: int = 0,
    unit_cost_cents: Any = 0,
    now: Stamp = None,
) -> ProgrammePrint:
    """Record the programme print run for one performance."""
    get_performance(conn, performance_id)
    if printed_count < 0 or distributed_count < 0:
        raise conflict("programme_count_negative", "programme counts cannot be negative")
    if distributed_count > printed_count:
        raise conflict("programme_over_distributed", "distributed cannot exceed printed")
    existing = conn.execute(
        "SELECT id FROM programme_prints WHERE performance_id = ?",
        (performance_id,),
    ).fetchone()
    if existing is not None:
        raise conflict("programme_print_exists", "performance already has a print run")
    return _PRINTS.create(
        conn,
        {
            "performance_id": performance_id,
            "printed_count": printed_count,
            "distributed_count": distributed_count,
            "unit_cost_cents": int(clean_value("unit_cost_cents", unit_cost_cents, _MONEY)),
            "printed_on": parse_date("printed_on", printed_on).isoformat(),
            "status": "printed",
        },
        actor,
        now,
    )


def programme_waste(conn: Conn, production_id: int) -> dict[str, Any]:
    """Printed against distributed programmes for a production."""
    programme_rows = query_dicts(
        conn,
        """
        SELECT pp.printed_count, pp.distributed_count, pp.unit_cost_cents
        FROM programme_prints pp
        JOIN performances p ON p.id = pp.performance_id
        WHERE p.production_id = ?
        """,
        (production_id,),
    )
    printed = sum(int(row["printed_count"]) for row in programme_rows)
    distributed = sum(int(row["distributed_count"]) for row in programme_rows)
    waste = printed - distributed
    return {
        "production_id": production_id,
        "print_runs": len(programme_rows),
        "printed": printed,
        "distributed": distributed,
        "waste": waste,
        "waste_bp": int(waste * 10000 / printed) if printed else 0,
        "print_cost_cents": sum(
            int(row["printed_count"]) * int(row["unit_cost_cents"]) for row in programme_rows
        ),
        "waste_cost_cents": sum(
            (int(row["printed_count"]) - int(row["distributed_count"]))
            * int(row["unit_cost_cents"])
            for row in programme_rows
        ),
    }
