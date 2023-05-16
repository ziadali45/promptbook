"""Production budgets: planned, committed, and actual cents."""

from __future__ import annotations

from dataclasses import dataclass

from promptbook.family import Family, TimestampedRecord
from promptbook.productions import get_production
from promptbook.validation import FieldSpec

CATEGORIES = (
    "venue", "cast", "crew", "set", "costume", "props",
    "marketing", "rights", "travel", "other",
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
