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
from promptbook.store import Conn, Stamp, audit_event, mutation, query_dicts, update_row
from promptbook.transitions import status_setter
from promptbook.validation import FieldSpec, clean_fields, require_present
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


def record_reading(
    conn: Conn,
    meter_id: int,
    *,
    actor: str,
    now: Stamp = None,
    **values: Any,
) -> MeterReading:
    """Record a reading, deriving usage from the previous value."""
    read_on = values.pop("read_on", None)
    reading_values = clean_fields(values, _READING_SPECS, partial=False)
    require_present(reading_values, "meter_reading", "reading_value")
    if not isinstance(read_on, str) or not read_on:
        raise conflict("reading_date_required", "a reading needs its date")
    reading_value = int(reading_values["reading_value"] or 0)
    with mutation(conn, actor, now) as (_actor, stamp):
        meter = get_meter(conn, meter_id)
        if meter.status != "active":
            raise conflict("meter_retired", "a retired meter takes no readings")
        if reading_value < meter.last_reading:
            raise conflict("meter_rollback", "reading below the previous value")
        if meter.last_read_on and read_on < meter.last_read_on:
            raise conflict("reading_out_of_order", "readings arrive in date order")
        reading_row = {
            **reading_values,
            "meter_id": meter_id,
            "read_on": read_on,
            "usage_units": reading_value - meter.last_reading,
            "status": "recorded",
        }
        reading = _READINGS.create(conn, reading_row, actor, now)
        update_row(
            conn,
            "utility_meters",
            meter_id,
            {"last_reading": reading_value, "last_read_on": read_on, "updated_at": stamp},
        )
        audit_event(
            conn, _actor, stamp, "meter_reading.recorded", "meter_reading", reading.id, read_on
        )
    return reading


def meters_by_kind(conn: Conn) -> list[dict[str, Any]]:
    """Active meters and latest readings grouped by kind."""
    return query_dicts(
        conn,
        """
        SELECT kind, COUNT(*) AS meters,
               SUM(status = 'active') AS active_meters,
               MAX(last_read_on) AS latest_read_on
        FROM utility_meters
        GROUP BY kind
        ORDER BY meters DESC, kind
        """,
    )


def usage_by_supplier(conn: Conn) -> list[dict[str, Any]]:
    """Recorded usage and cost grouped by supplier and kind."""
    return query_dicts(
        conn,
        """
        SELECT COALESCE(NULLIF(m.supplier, ''), 'unassigned') AS supplier,
               m.kind AS kind, COUNT(r.id) AS readings,
               SUM(r.usage_units) AS usage_units,
               SUM(r.cost_cents) AS cost_cents,
               SUM(r.status = 'disputed') AS disputed_readings
        FROM utility_meters m
        JOIN meter_readings r ON r.meter_id = m.id
        WHERE r.status != 'estimated'
        GROUP BY supplier, m.kind
        ORDER BY cost_cents DESC, supplier
        """,
    )
