"""Production budgets: planned, committed, and actual cents."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from promptbook.budget_reports import budget_totals, budget_variance
from promptbook.errors import conflict
from promptbook.family import Family, TimestampedRecord
from promptbook.productions import get_production
from promptbook.store import Conn, Stamp, query_dicts
from promptbook.transitions import status_setter
from promptbook.validation import FieldSpec, clean_fields

__all__ = ["budget_totals", "budget_variance"]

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


def forecast_at_completion(conn: Conn, production_id: int) -> dict[str, Any]:
    """Expected final spend: actuals plus unspent commitments.

    A line forecast is the greater of actual and committed,
    because committed money is already owed even where the
    invoice has not landed; planned-but-uncommitted money
    is reported as headroom, not assumed spent.
    """
    get_production(conn, production_id)
    row = conn.execute(
        """
        SELECT COALESCE(SUM(planned_cents), 0) AS planned_cents,
               COALESCE(SUM(MAX(actual_cents, committed_cents)), 0)
                   AS forecast_cents,
               COALESCE(SUM(actual_cents), 0) AS actual_cents,
               COALESCE(SUM(committed_cents), 0) AS committed_cents
        FROM budget_lines
        WHERE production_id = ? AND status != 'closed'
        """,
        (production_id,),
    ).fetchone()
    planned, forecast = int(row[0]), int(row[1])
    return {
        "production_id": production_id,
        "planned_cents": planned,
        "forecast_cents": forecast,
        "actual_cents": int(row[2]),
        "committed_cents": int(row[3]),
        "headroom_cents": planned - forecast,
        "over_plan": forecast > planned,
    }


def commit_spend(
    conn: Conn,
    line_id: int,
    *,
    actor: str,
    amount_cents: int,
    now: Stamp = None,
) -> BudgetLine:
    """Commit spend against a budget line, capped at the plan.

    Committing beyond the planned amount is refused rather
    than clamped: the overspend decision belongs in a
    revised plan, not hidden inside a commitment.
    """
    line = get_line(conn, line_id)
    if line.status in ("frozen", "closed"):
        raise conflict("budget_line_frozen", "a frozen budget line cannot change")
    if amount_cents <= 0:
        raise conflict("commitment_amount_required", "a commitment needs an amount")
    committed = line.committed_cents + amount_cents
    if committed > line.planned_cents:
        raise conflict("commitment_exceeds_plan", "commitment exceeds the planned amount")
    return _LINES.update(conn, line_id, {"committed_cents": committed}, actor, now)


def record_actual(
    conn: Conn,
    line_id: int,
    *,
    actor: str,
    amount_cents: int,
    now: Stamp = None,
) -> BudgetLine:
    """Record actual spend against a budget line.

    Actuals may exceed the plan — that is the variance
    the reports exist to show — but a frozen or closed
    line takes no new spend.
    """
    line = get_line(conn, line_id)
    if line.status in ("frozen", "closed"):
        raise conflict("budget_line_frozen", "a frozen budget line cannot change")
    if amount_cents <= 0:
        raise conflict("actual_amount_required", "actual spend needs an amount")
    actual = line.actual_cents + amount_cents
    return _LINES.update(conn, line_id, {"actual_cents": actual}, actor, now)


def approve_all_lines(
    conn: Conn,
    production_id: int,
    *,
    actor: str,
    approved_by: str,
    now: Stamp = None,
) -> int:
    """Approve every draft budget line for a production.

    Approval is all-or-nothing per production budget:
    approving line by line invites a half-approved plan
    that nobody owns. Returns lines approved.
    """
    get_production(conn, production_id)
    if not approved_by.strip():
        raise conflict("approved_by_required", "approval needs an approver")
    drafts = list_lines(conn, production_id, status="draft", limit=500).items
    for line in drafts:
        set_line_status(
            conn,
            line.id,
            actor=actor,
            status="approved",
            approved_by=approved_by,
            now=now,
        )
    return len(drafts)


def contingency_status(
    conn: Conn, production_id: int, *, contingency_bp: int = 1000
) -> dict[str, Any]:
    """Forecast spend against plan plus contingency allowance.

    Contingency is a slice of the planned total held for
    the unknown; this reports whether forecast spend has
    started eating it, and by how much.
    """
    forecast = forecast_at_completion(conn, production_id)
    planned = int(forecast["planned_cents"])
    allowance = planned * contingency_bp // 10000
    forecast_cents = int(forecast["forecast_cents"])
    return {
        "production_id": production_id,
        "planned_cents": planned,
        "contingency_bp": contingency_bp,
        "contingency_cents": allowance,
        "forecast_cents": forecast_cents,
        "contingency_used_cents": max(forecast_cents - planned, 0),
        "within_contingency": forecast_cents <= planned + allowance,
    }


def draft_lines_awaiting(conn: Conn, production_id: int) -> list[dict[str, Any]]:
    """Draft budget lines still awaiting approval, largest first."""
    get_production(conn, production_id)
    return query_dicts(
        conn,
        """
        SELECT id AS budget_line_id, category, description,
               planned_cents, committed_cents, actual_cents, updated_at
        FROM budget_lines
        WHERE production_id = ? AND status = 'draft'
        ORDER BY planned_cents DESC, category
        """,
        (production_id,),
    )


def category_forecast(conn: Conn, production_id: int) -> list[dict[str, Any]]:
    """Forecast final spend per budget category."""
    get_production(conn, production_id)
    forecast_rows = query_dicts(
        conn,
        """
        SELECT category,
               SUM(planned_cents) AS planned_cents,
               SUM(MAX(actual_cents, committed_cents)) AS forecast_cents,
               SUM(actual_cents) AS actual_cents
        FROM budget_lines
        WHERE production_id = ? AND status != 'closed'
        GROUP BY category
        ORDER BY category
        """,
        (production_id,),
    )
    for category_row in forecast_rows:
        category_row["headroom_cents"] = int(category_row["planned_cents"]) - int(
            category_row["forecast_cents"]
        )
    return forecast_rows


def burn_rate(conn: Conn, production_id: int, *, elapsed_bp: int) -> dict[str, Any]:
    """Spend pace against how far through the run we are.

    ``elapsed_bp`` is the caller's measure of progress
    (rehearsals done, performances played); burn ahead
    of it by more than a tenth flags the production.
    """
    get_production(conn, production_id)
    if not 0 <= elapsed_bp <= 10000:
        raise conflict("elapsed_bp_range", "elapsed_bp must be within 0..10000")
    row = conn.execute(
        """
        SELECT COALESCE(SUM(planned_cents), 0) AS planned_cents,
               COALESCE(SUM(committed_cents), 0) AS committed_cents,
               COALESCE(SUM(actual_cents), 0) AS actual_cents
        FROM budget_lines
        WHERE production_id = ? AND status != 'closed'
        """,
        (production_id,),
    ).fetchone()
    planned, committed, actual = int(row[0]), int(row[1]), int(row[2])
    spent_bp = actual * 10000 // planned if planned else 0
    return {
        "production_id": production_id,
        "planned_cents": planned,
        "committed_cents": committed,
        "actual_cents": actual,
        "elapsed_bp": elapsed_bp,
        "spent_bp": spent_bp,
        "ahead_bp": spent_bp - elapsed_bp,
        "burning_fast": spent_bp - elapsed_bp > 1000,
    }
