"""Budget transfers: moving planned money between lines."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from promptbook.budgets import get_line
from promptbook.errors import conflict
from promptbook.family import Family, TimestampedRecord
from promptbook.productions import get_production
from promptbook.store import Conn, Stamp, mutation, query_dicts, update_row
from promptbook.timeutil import parse_date


@dataclass(frozen=True)
class BudgetTransfer(TimestampedRecord):
    production_id: int
    from_line_id: int
    to_line_id: int
    amount_cents: int
    reason: str
    transferred_on: str
    approved_by: str
    notes: str


_TRANSFERS = Family("budget_transfers", BudgetTransfer, "budget_transfer")
get_transfer = _TRANSFERS.get
list_transfers = _TRANSFERS.child_lister(get_production, "production_id", "transferred_on")


def transfer_budget(
    conn: Conn,
    from_line_id: int,
    to_line_id: int,
    *,
    actor: str,
    amount_cents: int,
    transferred_on: str,
    reason: str = "",
    approved_by: str = "",
    now: Stamp = None,
) -> BudgetTransfer:
    """Move planned money between live lines of one production.

    The source cannot give away money already committed
    or spent, however the plan originally read.
    """
    source_line = get_line(conn, from_line_id)
    target_line = get_line(conn, to_line_id)
    if source_line.production_id != target_line.production_id:
        raise conflict("transfer_cross_production", "lines belong to different productions")
    if from_line_id == to_line_id:
        raise conflict("transfer_same_line", "a line cannot transfer to itself")
    if amount_cents <= 0:
        raise conflict("transfer_amount_required", "a transfer needs an amount")
    for budget_line in (source_line, target_line):
        if budget_line.status in ("frozen", "closed"):
            raise conflict("budget_line_frozen", "a frozen budget line cannot change")
    available = source_line.planned_cents - max(
        source_line.committed_cents, source_line.actual_cents
    )
    if amount_cents > available:
        raise conflict("transfer_exceeds_available", "transfer exceeds uncommitted plan")
    with mutation(conn, actor, now) as (_actor, stamp):
        source_plan = {"planned_cents": source_line.planned_cents - amount_cents}
        target_plan = {"planned_cents": target_line.planned_cents + amount_cents}
        update_row(conn, "budget_lines", from_line_id, {**source_plan, "updated_at": stamp})
        update_row(conn, "budget_lines", to_line_id, {**target_plan, "updated_at": stamp})
        return _TRANSFERS.create(
            conn,
            {
                "production_id": source_line.production_id,
                "from_line_id": from_line_id,
                "to_line_id": to_line_id,
                "amount_cents": amount_cents,
                "reason": reason.strip(),
                "transferred_on": parse_date("transferred_on", transferred_on).isoformat(),
                "approved_by": approved_by.strip(),
                "notes": "",
            },
            actor,
            now,
        )


def transfer_history(conn: Conn, production_id: int) -> list[dict[str, Any]]:
    """Budget transfers with line categories, newest first."""
    get_production(conn, production_id)
    return query_dicts(
        conn,
        """
        SELECT t.id AS transfer_id, t.transferred_on,
               f.category AS from_category, t.amount_cents,
               d.category AS to_category, t.reason, t.approved_by
        FROM budget_transfers t
        JOIN budget_lines f ON f.id = t.from_line_id
        JOIN budget_lines d ON d.id = t.to_line_id
        WHERE t.production_id = ?
        ORDER BY t.transferred_on DESC, t.id DESC
        """,
        (production_id,),
    )
