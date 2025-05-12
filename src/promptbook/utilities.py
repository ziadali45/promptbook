"""Utility meters and readings for venue running costs.

A reading is recorded against a meter; usage is the
difference from the previous reading, so a rollback is
refused instead of silently booking negative usage.
Retiring a meter with a disputed reading is blocked
until the dispute settles.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from promptbook.errors import conflict
from promptbook.family import Family, TimestampedRecord
from promptbook.store import Conn, query_dicts
from promptbook.transitions import status_setter
from promptbook.validation import FieldSpec
from promptbook.venues import get_venue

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
get_meter = _METERS.get
update_meter = _METERS.updater(_METER_SPECS, unique_field="code")
list_meters = _METERS.lister("code", {"status": METER_STATUSES, "kind": METER_KINDS}, active=False)

install_meter = _METERS.creator(
    _METER_SPECS,
    "code",
    "kind",
    "unit",
    defaults={"last_reading": 0, "status": "active"},
    active=False,
    dates=("last_read_on",),
    refs=(("venue_id", get_venue),),
    unique_field="code",
)


def _meter_guard(conn: Conn, meter: UtilityMeter, target: str, extra: dict[str, Any]) -> None:
    if target == "retired":
        disputed = query_dicts(
            conn,
            """
            SELECT COUNT(*) AS disputed FROM meter_readings
            WHERE meter_id = ? AND status = 'disputed'
            """,
            (meter.id,),
        )
        if int(disputed[0]["disputed"]):
            raise conflict("meter_disputed_reading", "settle the disputed reading first")


set_meter_status = status_setter(
    "utility_meters",
    "utility_meter",
    get_meter,
    METER_STATUSES,
    METER_TRANSITIONS,
    guard=_meter_guard,
)


READING_STATUSES = ("recorded", "estimated", "disputed", "settled")
READING_TRANSITIONS = {
    "recorded": ("disputed", "settled"),
    "estimated": ("recorded", "disputed"),
    "disputed": ("settled",),
    "settled": (),
}


@dataclass(frozen=True)
class MeterReading(TimestampedRecord):
    meter_id: int
    read_on: str
    reading_value: int
    usage_units: int
    cost_cents: int
    status: str
    notes: str

    @property
    def disputed(self) -> bool:
        return self.status == "disputed"


_READINGS = Family("meter_readings", MeterReading, "meter_reading")
_READING_SPECS: dict[str, FieldSpec] = {
    "reading_value": ("int", (0, 100000000, True)),
    "cost_cents": ("money_cents", (0, 100000000, False)),
    "notes": ("optional_text", 500),
}
get_reading = _READINGS.get
update_reading = _READINGS.updater(_READING_SPECS)
list_readings = _READINGS.child_lister(get_meter, "meter_id", "read_on", READING_STATUSES)
set_reading_status = status_setter(
    "meter_readings",
    "meter_reading",
    get_reading,
    READING_STATUSES,
    READING_TRANSITIONS,
)
