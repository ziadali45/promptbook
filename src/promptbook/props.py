"""Props: physical items a production needs on stage."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from promptbook.errors import conflict
from promptbook.family import Family, TimestampedRecord
from promptbook.inventory import (
    ASSIGNMENT_STATUSES,
    CONDITIONS,
    ASSIGNMENT_TRANSITIONS,
    base_specs,
    check_available,
    committed_quantity,
)
from promptbook.productions import get_production
from promptbook.reporting import grouped_count
from promptbook.store import Conn, Stamp, query_dicts
from promptbook.timeutil import parse_date
from promptbook.transitions import apply_status, check_transition
from promptbook.validation import FieldSpec, clean_fields

CATEGORIES = (
    "general",
    "furniture",
    "hand_prop",
    "weapon",
    "food",
    "paper",
    "electronic",
    "other",
)


@dataclass(frozen=True)
class Prop(TimestampedRecord):
    code: str
    name: str
    category: str
    quantity: int
    condition: str
    location: str
    owner: str
    replacement_cost_cents: int | None
    notes: str
    active: int


_PROPS = Family("props", Prop, "prop")
_SPECS: dict[str, FieldSpec] = {
    **base_specs("replacement_cost_cents"),
    "category": ("choice", CATEGORIES),
    "quantity": ("int", (0, 100000, False)),
    "owner": ("optional_text", 120),
}

create_prop = _PROPS.creator(
    _SPECS,
    "code",
    "name",
    defaults={"category": "general", "quantity": 1, "condition": "good"},
    unique_field="code",
)
get_prop = _PROPS.get
list_props = _PROPS.lister("code", "condition", CONDITIONS)
update_prop = _PROPS.updater(_SPECS, unique_field="code")
set_prop_active = _PROPS.active
