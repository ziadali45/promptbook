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
