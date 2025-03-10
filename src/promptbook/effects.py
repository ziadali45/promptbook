"""Special effects and their safety checks.

An effect is planned, approved, and only fired through
the firing action, which requires a passed safety check
and an unexpired operator licence. Each firing moves
the count and the spent total together.
"""

from __future__ import annotations

from dataclasses import dataclass

from promptbook.family import Family, TimestampedRecord
from promptbook.validation import FieldSpec

EFFECT_KINDS = ("pyro", "smoke", "flame", "confetti", "water", "strobe")
EFFECT_STATUSES = ("planned", "approved", "suspended", "retired")
EFFECT_TRANSITIONS = {
    "planned": ("approved", "retired"),
    "approved": ("suspended", "retired"),
    "suspended": ("approved", "retired"),
    "retired": ("planned",),
}


@dataclass(frozen=True)
class SpecialEffect(TimestampedRecord):
    code: str
    name: str
    kind: str
    production_id: int | None
    operator_name: str
    licence_expires_on: str | None
    unit_cost_cents: int
    fired_count: int
    spent_cents: int
    status: str
    notes: str

    @property
    def average_cost_cents(self) -> int:
        if not self.fired_count:
            return 0
        return self.spent_cents // self.fired_count


_EFFECTS = Family("special_effects", SpecialEffect, "special_effect")
_EFFECT_SPECS: dict[str, FieldSpec] = {
    "code": ("code", 32),
    "name": ("text", 200),
    "kind": ("choice", EFFECT_KINDS),
    "operator_name": ("optional_text", 160),
    "unit_cost_cents": ("money_cents", (0, 10_000_000_000, False)),
    "notes": ("optional_text", 500),
}
