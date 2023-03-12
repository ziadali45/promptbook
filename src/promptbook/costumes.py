"""Costumes: garments, cleaning state, and fittings."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from promptbook.errors import conflict
from promptbook.family import Family, TimestampedRecord
from promptbook.inventory import CONDITIONS, base_specs
from promptbook.people import get_person
from promptbook.productions import get_production
from promptbook.reporting import grouped_count
from promptbook.roles import get_role
from promptbook.store import Conn, Stamp, query_dicts
from promptbook.timeutil import parse_date
from promptbook.transitions import apply_status, check_transition
from promptbook.validation import FieldSpec, clean_fields

CLEANING_STATES = ("clean", "needs_cleaning", "at_cleaners")
FITTING_STATUSES = ("scheduled", "fitted", "alterations", "ready", "cancelled")
FITTING_TRANSITIONS = {
    "scheduled": ("fitted", "cancelled"),
    "fitted": ("alterations", "ready", "cancelled"),
    "alterations": ("fitted", "ready", "cancelled"),
    "ready": (),
    "cancelled": (),
}


@dataclass(frozen=True)
class Costume(TimestampedRecord):
    code: str
    name: str
    size: str
    period: str
    condition: str
    cleaning_state: str
    maker: str
    location: str
    cost_cents: int | None
    notes: str
    active: int


_COSTUMES = Family("costumes", Costume, "costume")
_SPECS: dict[str, FieldSpec] = {
    **base_specs("cost_cents"),
    "size": ("optional_text", 40),
    "period": ("optional_text", 80),
    "cleaning_state": ("choice", CLEANING_STATES),
    "maker": ("optional_text", 120),
}

create_costume = _COSTUMES.creator(
    _SPECS,
    "code",
    "name",
    defaults={"condition": "good", "cleaning_state": "clean"},
    unique_field="code",
)
get_costume = _COSTUMES.get
list_costumes = _COSTUMES.lister("code", "condition", CONDITIONS)
update_costume = _COSTUMES.updater(_SPECS, unique_field="code")
set_costume_active = _COSTUMES.active


def cleaning_summary(conn: Conn) -> list[dict[str, Any]]:
    return grouped_count(conn, "costumes", "cleaning_state", "costumes")


def cleaning_queue(conn: Conn) -> list[dict[str, Any]]:
    return query_dicts(
        conn,
        """
        SELECT id AS costume_id, code, name, cleaning_state, location
        FROM costumes
        WHERE active = 1 AND cleaning_state != 'clean'
        ORDER BY cleaning_state, code
        """,
    )


@dataclass(frozen=True)
class CostumeFitting(TimestampedRecord):
    costume_id: int
    person_id: int
    production_id: int
    role_id: int | None
    fitting_on: str
    status: str
    measurements: str
    alteration_notes: str
    due_on: str | None
    notes: str


_FITTINGS = Family("costume_fittings", CostumeFitting, "costume_fitting")
_FITTING_SPECS: dict[str, FieldSpec] = {
    "measurements": ("optional_text", 500),
    "alteration_notes": ("optional_text", 500),
    "notes": ("optional_text", 500),
}

get_fitting = _FITTINGS.get
list_fittings = _FITTINGS.child_lister(
    get_production, "production_id", "fitting_on",
    status_choices=FITTING_STATUSES,
)


def schedule_fitting(
    conn: Conn,
    costume_id: int,
    person_id: int,
    production_id: int,
    *,
    actor: str,
    fitting_on: str,
    role_id: int | None = None,
    due_on: str | None = None,
    now: Stamp = None,
    **values: Any,
) -> CostumeFitting:
    costume = get_costume(conn, costume_id)
    get_person(conn, person_id)
    get_production(conn, production_id)
    if role_id is not None:
        get_role(conn, role_id)
    if not costume.active or costume.condition in ("lost", "retired"):
        raise conflict(
            "costume_unavailable", "costume is not available for fitting"
        )
    cleaned = clean_fields(values, _FITTING_SPECS, partial=False)
    row = {
        **cleaned,
        "costume_id": costume_id,
        "person_id": person_id,
        "production_id": production_id,
        "role_id": role_id,
        "fitting_on": parse_date("fitting_on", fitting_on).isoformat(),
        "status": "scheduled",
        "due_on": parse_date("due_on", due_on).isoformat() if due_on else None,
    }
    return _FITTINGS.create(conn, row, actor, now)


def set_fitting_status(
    conn: Conn,
    fitting_id: int,
    *,
    actor: str,
    status: str,
    now: Stamp = None,
) -> CostumeFitting:
    fitting = get_fitting(conn, fitting_id)
    check_transition(
        "costume_fitting",
        fitting.status,
        status,
        FITTING_STATUSES,
        FITTING_TRANSITIONS,
    )
    apply_status(
        conn,
        "costume_fittings",
        "costume_fitting",
        fitting_id,
        status,
        actor=actor,
        now=now,
    )
    return get_fitting(conn, fitting_id)


def costume_plot(conn: Conn, production_id: int) -> list[dict[str, Any]]:
    get_production(conn, production_id)
    return query_dicts(
        conn,
        """
        SELECT f.id AS fitting_id, c.code AS costume_code,
               c.name AS costume_name, p.name AS person_name,
               r.name AS role_name, f.fitting_on, f.status,
               f.due_on, c.cleaning_state
        FROM costume_fittings f
        JOIN costumes c ON c.id = f.costume_id
        JOIN people p ON p.id = f.person_id
        LEFT JOIN roles r ON r.id = f.role_id
        WHERE f.production_id = ?
        ORDER BY f.fitting_on, c.code
        """,
        (production_id,),
    )
