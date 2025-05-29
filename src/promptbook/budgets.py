"""Production budgets: planned, committed, and actual cents."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from promptbook.errors import conflict
from promptbook.family import Family, TimestampedRecord
from promptbook.productions import get_production
from promptbook.store import Conn, Stamp, query_dicts
from promptbook.transitions import status_setter
from promptbook.validation import FieldSpec, clean_fields

CATEGORIES = (
    "venue",
    "cast",
    "crew",
    "set",
    "costume",
    "props",
    "marketing",
    "rights",
    "travel",
    "other",
)
STATUSES = ("draft", "approved", "frozen", "closed")
TRANSITIONS = {
    "draft": ("approved", "closed"),
    "approved": ("frozen", "draft", "closed"),
    "frozen": ("closed",),
    "closed": (),
}
_MONEY = ("money_cents", (0, 2_000_000_000, False))


@dataclass(frozen=True)
class BudgetLine(TimestampedRecord):
    production_id: int
    category: str
    description: str
    planned_cents: int
    committed_cents: int
    actual_cents: int
    status: str
    approved_by: str
    notes: str


_LINES = Family("budget_lines", BudgetLine, "budget_line")
_SPECS: dict[str, FieldSpec] = {
    "category": ("choice", CATEGORIES),
    "description": ("optional_text", 200),
    "planned_cents": _MONEY,
    "committed_cents": _MONEY,
    "actual_cents": _MONEY,
    "notes": ("optional_text", 500),
}

get_line = _LINES.get
list_lines = _LINES.child_lister(
    get_production, "production_id", "category", status_choices=STATUSES
)


create_line = _LINES.child_creator(
    get_production,
    "production_id",
    _SPECS,
    "category",
    defaults={"planned_cents": 0, "committed_cents": 0, "actual_cents": 0},
    extra={"status": "draft", "approved_by": ""},
)


def update_line(
    conn: Conn, line_id: int, *, actor: str, now: Stamp = None, **values: Any
) -> BudgetLine:
    line = get_line(conn, line_id)
    if line.status in ("frozen", "closed"):
        raise conflict("budget_line_frozen", "a frozen budget line cannot change")
    cleaned = clean_fields(values, _SPECS, partial=True)
    return _LINES.update(conn, line_id, cleaned, actor, now)


def _approval_guard(_conn: Conn, _line: BudgetLine, status: str, extra: dict[str, Any]) -> None:
    approver = extra.pop("approved_by", None)
    if status == "approved":
        if not approver or not str(approver).strip():
            raise conflict("approved_by_required", "approval needs an approver")
        extra["approved_by"] = str(approver).strip()[:120]


set_line_status = status_setter(
    "budget_lines",
    "budget_line",
    get_line,
    STATUSES,
    TRANSITIONS,
    guard=_approval_guard,
)


def budget_variance(conn: Conn, production_id: int) -> list[dict[str, Any]]:
    """Planned vs committed vs actual per category, in cents.

    Variance is planned minus actual: positive means money
    remains, negative means the category overspent. The
    committed-but-unspent remainder is reported separately
    so a category can look underspent while already owing.
    """
    get_production(conn, production_id)
    return query_dicts(
        conn,
        """
        SELECT category, COUNT(*) AS lines,
               SUM(planned_cents) AS planned_cents,
               SUM(committed_cents) AS committed_cents,
               SUM(actual_cents) AS actual_cents,
               SUM(planned_cents) - SUM(actual_cents) AS variance_cents,
               SUM(committed_cents) - SUM(actual_cents) AS owing_cents
        FROM budget_lines
        WHERE production_id = ? AND status != 'closed'
        GROUP BY category
        ORDER BY category
        """,
        (production_id,),
    )


def budget_totals(conn: Conn, production_id: int) -> dict[str, Any]:
    rows = budget_variance(conn, production_id)
    totals: dict[str, Any] = {"production_id": production_id, "categories": len(rows)}
    for field in ("planned_cents", "committed_cents", "actual_cents", "variance_cents"):
        totals[field] = sum(int(row[field]) for row in rows)
    return totals


def overspend_lines(conn: Conn, production_id: int) -> list[dict[str, Any]]:
    """Budget lines whose actuals already exceed the plan.

    Only live lines count: a closed line's overspend is
    history, while an approved or draft line over plan is
    still a decision somebody has to fund or cut.
    """
    get_production(conn, production_id)
    return query_dicts(
        conn,
        """
        SELECT id AS budget_line_id, category, description,
               planned_cents, committed_cents, actual_cents,
               actual_cents - planned_cents AS overspend_cents,
               status
        FROM budget_lines
        WHERE production_id = ? AND status != 'closed'
          AND actual_cents > planned_cents
        ORDER BY overspend_cents DESC, category
        """,
        (production_id,),
    )


def category_share(conn: Conn, production_id: int) -> list[dict[str, Any]]:
    """Each category's share of the planned budget, in bp."""
    rows = budget_variance(conn, production_id)
    planned_total = sum(int(row["planned_cents"]) for row in rows)
    for row in rows:
        planned = int(row["planned_cents"])
        row["share_bp"] = planned * 10000 // planned_total if planned_total else 0
    return rows
