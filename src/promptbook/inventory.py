"""Shared inventory seam for props and costumes.

Both registers track physical items with a condition, a
location, and a replacement or purchase cost in USD
cents. Assignments move items out to a production and
back; the status graph and availability arithmetic live
here once.
"""

from __future__ import annotations

from promptbook.errors import conflict
from promptbook.store import Conn
from promptbook.validation import FieldSpec

CONDITIONS = ("good", "fair", "damaged", "lost", "retired")
ASSIGNMENT_STATUSES = (
    "reserved",
    "checked_out",
    "returned",
    "lost",
    "damaged",
    "cancelled",
)
ASSIGNMENT_TRANSITIONS = {
    "reserved": ("checked_out", "cancelled"),
    "checked_out": ("returned", "lost", "damaged"),
    "returned": (),
    "lost": (),
    "damaged": (),
    "cancelled": (),
}
LIVE_ASSIGNMENT_STATUSES = ("reserved", "checked_out")


def base_specs(cost_field: str) -> dict[str, FieldSpec]:
    return {
        "code": ("code", 32),
        "name": ("text", 160),
        "condition": ("choice", CONDITIONS),
        "location": ("optional_text", 160),
        cost_field: ("money_cents", (0, 100_000_000, False)),
        "notes": ("optional_text", 500),
    }


def committed_quantity(
    conn: Conn, table: str, item_field: str, item_id: int
) -> int:
    placeholders = ", ".join("?" for _ in LIVE_ASSIGNMENT_STATUSES)
    row = conn.execute(
        f"""
        SELECT COALESCE(SUM(quantity), 0) FROM {table}
        WHERE {item_field} = ? AND status IN ({placeholders})
        """,
        (item_id, *LIVE_ASSIGNMENT_STATUSES),
    ).fetchone()
    return int(row[0])


def check_available(
    entity: str, owned: int, committed: int, requested: int
) -> None:
    if requested > owned - committed:
        raise conflict(
            f"{entity}_unavailable",
            f"only {owned - committed} of {owned} available",
        )
