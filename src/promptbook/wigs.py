"""Wig stock and wig fittings for productions.

A fitting only completes while the wig is available to
wear, and retiring a wig with open fittings is refused.
"""

from __future__ import annotations

from dataclasses import dataclass

from promptbook.family import Family, TimestampedRecord
from promptbook.validation import FieldSpec

WIG_STATUSES = ("in_stock", "in_use", "cleaning", "repair", "retired")
WIG_TRANSITIONS = {
    "in_stock": ("in_use", "cleaning", "repair", "retired"),
    "in_use": ("in_stock", "cleaning", "repair"),
    "cleaning": ("in_stock", "repair"),
    "repair": ("in_stock", "retired"),
    "retired": ("in_stock",),
}


@dataclass(frozen=True)
class Wig(TimestampedRecord):
    code: str
    name: str
    style: str
    colour: str
    length_cm: int
    maker: str
    location: str
    production_id: int | None
    acquired_on: str | None
    cost_cents: int
    status: str
    notes: str

    @property
    def wearable(self) -> bool:
        return self.status in ("in_stock", "in_use")


_WIGS = Family("wig_stock", Wig, "wig")
_WIG_SPECS: dict[str, FieldSpec] = {
    "code": ("code", 32),
    "name": ("text", 200),
    "style": ("optional_text", 120),
    "colour": ("optional_text", 80),
    "length_cm": ("int", (0, 300, False)),
    "maker": ("optional_text", 160),
    "location": ("optional_text", 160),
    "cost_cents": ("money_cents", (0, 10_000_000_000, False)),
    "notes": ("optional_text", 500),
}
