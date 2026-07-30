"""Shared guards for cross-production analytics reports.

Every analytics report validates its window, limit, and
threshold arguments through these helpers so invalid input
is refused with a stable code instead of silently clamped.
Percentages are reported in basis points (10000 = 100%).
"""

from __future__ import annotations

from typing import Any

from promptbook.errors import validation
from promptbook.timeutil import as_of_day, window_days


def require_limit(limit: int, maximum: int = 500) -> int:
    if isinstance(limit, bool) or not isinstance(limit, int):
        raise validation("limit_invalid", "limit must be an integer")
    if not 1 <= limit <= maximum:
        raise validation("limit_invalid", f"limit must be 1..{maximum}")
    return limit


def require_threshold_bp(threshold_bp: int) -> int:
    if isinstance(threshold_bp, bool) or not isinstance(threshold_bp, int):
        raise validation("threshold_invalid", "threshold_bp must be an integer")
    if not 0 <= threshold_bp <= 10000:
        raise validation("threshold_invalid", "threshold_bp must be 0..10000")
    return threshold_bp


window = window_days
as_of_date = as_of_day


def share_bp(part: int, whole: int) -> int:
    """Basis-point share; an empty whole reports zero, not a crash."""
    if whole <= 0:
        return 0
    return (part * 10000) // whole


def with_share(
    records: list[dict[str, Any]], field: str, part: str, whole: str
) -> list[dict[str, Any]]:
    """Attach a basis-point share of one column over another."""
    for record in records:
        record[field] = share_bp(int(record[part] or 0), int(record[whole] or 0))
    return records


def with_total_share(records: list[dict[str, Any]], field: str, part: str) -> list[dict[str, Any]]:
    """Attach each record's share of the column total."""
    total = sum(int(record[part] or 0) for record in records)
    for record in records:
        record[field] = share_bp(int(record[part] or 0), total)
    return records


def count_by(
    rows: list[dict[str, Any]], field: str, choices: tuple[str, ...]
) -> dict[str, int]:
    """Count rows per choice, keeping zero counts visible."""
    return {
        choice: sum(1 for row in rows if row[field] == choice)
        for choice in choices
    }


def count_status(rows: list[dict[str, Any]], status: str) -> int:
    """Count summary rows carrying one status value."""
    return sum(1 for row in rows if row["status"] == status)
