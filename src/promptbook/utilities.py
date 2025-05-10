"""Utility meters and readings for venue running costs.

A reading is recorded against a meter; usage is the
difference from the previous reading, so a rollback is
refused instead of silently booking negative usage.
Retiring a meter with a disputed reading is blocked
until the dispute settles.
"""

from __future__ import annotations

from dataclasses import dataclass

from promptbook.family import Family, TimestampedRecord
from promptbook.validation import FieldSpec

METER_KINDS = ("electricity", "gas", "water", "heating")
METER_STATUSES = ("active", "retired")
METER_TRANSITIONS = {"active": ("retired",), "retired": ("active",)}


@dataclass(frozen=True)
class UtilityMeter(TimestampedRecord):
    code: str
    venue_id: int | None
    kind: str
    unit: str
    supplier: str
    account_reference: str
    last_reading: int
    last_read_on: str | None
    status: str
    notes: str

    @property
    def active(self) -> bool:
        return self.status == "active"


_METERS = Family("utility_meters", UtilityMeter, "utility_meter")
_METER_SPECS: dict[str, FieldSpec] = {
    "code": ("code", 32),
    "kind": ("choice", METER_KINDS),
    "unit": ("text", 40),
    "supplier": ("optional_text", 160),
    "account_reference": ("optional_text", 80),
    "notes": ("optional_text", 500),
}
