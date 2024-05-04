"""CLI leaves for productions, people, and rehearsals."""

from __future__ import annotations

from promptbook import people, productions, rehearsals
from promptbook.cli_register import (
    child_leaves,
    plain_report_leaf,
    register_family_leaves,
    status_leaf,
)
from promptbook.cli_report_leaves import window_report_leaf
from promptbook.cli_specs import CODE, NAME, NOTES, ArgSpec, Leaf

_PRODUCTION: tuple[ArgSpec, ...] = (
    CODE,
    ("title", "text", None),
    ("playwright", "text", None),
    NOTES,
)


PRODUCTION_LEAVES: tuple[Leaf, ...] = register_family_leaves(
    entity="production",
    specs=_PRODUCTION,
    creator=productions.create_production,
    lister=productions.list_productions,
    getter=productions.get_production,
    updater=productions.update_production,
    set_active=productions.set_production_active,
    list_fields=("id", "code", "title", "status", "opens_on", "closes_on", "active"),
    add_required=("code", "title"),
    add_specs=(("opens_on", "text", None), ("closes_on", "text", None)),
    choice_field="status",
    choice_values=productions.STATUSES,
    extra=(
        status_leaf("production", productions.set_production_status, productions.STATUSES),
        window_report_leaf(
            "opening",
            "productions opening in a window",
            productions.opening_between,
            ("production_id", "code", "title", "status", "opens_on", "closes_on"),
        ),
        plain_report_leaf(
            "summary",
            "production summary by status",
            productions.status_summary,
            ("status", "productions"),
        ),
    ),
)

_PERSON: tuple[ArgSpec, ...] = (
    CODE,
    NAME,
    ("kind", "choice", people.KINDS),
    ("email", "text", None),
    ("phone", "text", None),
    NOTES,
)


PEOPLE_LEAVES: tuple[Leaf, ...] = register_family_leaves(
    entity="person",
    specs=_PERSON,
    creator=people.create_person,
    lister=people.list_people,
    getter=people.get_person,
    updater=people.update_person,
    set_active=people.set_person_active,
    list_fields=("id", "code", "name", "kind", "email", "active"),
    add_required=("code", "name"),
    choice_field="kind",
    choice_values=people.KINDS,
    extra=(
        plain_report_leaf(
            "summary", "people summary by kind", people.kind_summary, ("kind", "people")
        ),
    ),
)

_REHEARSAL: tuple[ArgSpec, ...] = (
    ("venue", "text", None),
    ("called_by", "text", None),
    ("focus", "text", None),
    NOTES,
)

REHEARSAL_LEAVES: tuple[Leaf, ...] = child_leaves(
    entity="rehearsal",
    specs=_REHEARSAL,
    creator=rehearsals.schedule_rehearsal,
    lister=rehearsals.list_rehearsals,
    getter=rehearsals.get_rehearsal,
    updater=rehearsals.update_rehearsal,
    list_fields=("id", "rehearsal_on", "starts_at", "ends_at", "venue", "focus"),
    add_specs=(
        ("rehearsal_on", "text", None),
        ("starts_at", "text", None),
        ("ends_at", "text", None),
    ),
    add_required=("rehearsal_on", "starts_at", "ends_at", "called_by"),
    add_name="schedule",
    extra=(
        window_report_leaf(
            "between",
            "rehearsals in a window",
            rehearsals.rehearsals_between,
            (
                "rehearsal_id",
                "production_code",
                "rehearsal_on",
                "starts_at",
                "ends_at",
                "venue",
                "focus",
            ),
        ),
    ),
)
