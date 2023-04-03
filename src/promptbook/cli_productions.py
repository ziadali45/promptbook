"""CLI leaves for productions, people, and rehearsals."""

from __future__ import annotations

from typing import Any

from promptbook import people, productions, rehearsals
from promptbook.cli_core import (
    active_leaf,
    actor_call,
    list_result,
    page_handler,
    record_handler,
    show_leaf,
    update_leaf,
)
from promptbook.cli_core import require_conn as _conn
from promptbook.cli_specs import (
    ACTIVE,
    CODE,
    ID,
    NAME,
    NOTES,
    WINDOW_ARGS,
    ArgSpec,
    Leaf,
    args_with,
    flag_value,
    id_paging,
    list_args,
    spec_values,
)

_PRODUCTION: tuple[ArgSpec, ...] = (
    CODE,
    ("title", "text", None),
    ("playwright", "text", None),
    NOTES,
)


def _production_list_args(parser: Any) -> None:
    list_args((ACTIVE,))(parser)
    parser.add_argument("--status", choices=productions.STATUSES)


_production_list = page_handler(
    lambda a, c, limit, offset: productions.list_productions(
        _conn(c),
        active=flag_value(a.active),
        status=a.status,
        limit=limit,
        offset=offset,
    ),
    ("id", "code", "title", "status", "opens_on", "closes_on", "active"),
)

PRODUCTION_LEAVES: tuple[Leaf, ...] = (
    (
        "add",
        "add a production",
        record_handler(
            lambda a, c: actor_call(
                productions.create_production,
                c,
                opens_on=a.opens_on,
                closes_on=a.closes_on,
                **spec_values(a, _PRODUCTION),
            )
        ),
        args_with(
            (*_PRODUCTION, ("opens_on", "text", None), ("closes_on", "text", None)),
            required=("code", "title"),
        ),
    ),
    ("list", "list productions", _production_list, _production_list_args),
    show_leaf("show", "production", productions.get_production),
    update_leaf("update", "a production", _PRODUCTION, productions.update_production),
    active_leaf("set-active", "a production", productions.set_production_active),
    (
        "status",
        "set production status",
        record_handler(
            lambda a, c: actor_call(
                productions.set_production_status, c, a.id, status=a.status
            )
        ),
        args_with(
            (("status", "choice", productions.STATUSES),),
            ID,
            required=("id", "status"),
        ),
    ),
    (
        "opening",
        "productions opening in a window",
        lambda a, c: list_result(
            productions.opening_between(_conn(c), since=a.since, until=a.until),
            ("production_id", "code", "title", "status", "opens_on", "closes_on"),
        ),
        WINDOW_ARGS,
    ),
    (
        "summary",
        "production summary by status",
        lambda a, c: list_result(
            productions.status_summary(_conn(c)), ("status", "productions")
        ),
        args_with(()),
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


def _person_list_args(parser: Any) -> None:
    list_args((ACTIVE,))(parser)
    parser.add_argument("--kind", choices=people.KINDS)


_person_list = page_handler(
    lambda a, c, limit, offset: people.list_people(
        _conn(c),
        active=flag_value(a.active),
        kind=a.kind,
        limit=limit,
        offset=offset,
    ),
    ("id", "code", "name", "kind", "email", "active"),
)

PEOPLE_LEAVES: tuple[Leaf, ...] = (
    (
        "add",
        "add a person",
        record_handler(
            lambda a, c: actor_call(
                people.create_person, c, **spec_values(a, _PERSON)
            )
        ),
        args_with(_PERSON, required=("code", "name")),
    ),
    ("list", "list people", _person_list, _person_list_args),
    show_leaf("show", "person", people.get_person),
    update_leaf("update", "a person", _PERSON, people.update_person),
    active_leaf("set-active", "a person", people.set_person_active),
    (
        "summary",
        "people summary by kind",
        lambda a, c: list_result(
            people.kind_summary(_conn(c)), ("kind", "people")
        ),
        args_with(()),
    ),
)

_REHEARSAL: tuple[ArgSpec, ...] = (
    ("rehearsal_on", "text", None),
    ("starts_at", "text", None),
    ("ends_at", "text", None),
    ("venue", "text", None),
    ("called_by", "text", None),
    ("focus", "text", None),
    NOTES,
)

REHEARSAL_LEAVES: tuple[Leaf, ...] = (
    (
        "schedule",
        "schedule a rehearsal",
        record_handler(
            lambda a, c: actor_call(
                rehearsals.schedule_rehearsal,
                c,
                a.id,
                **spec_values(a, _REHEARSAL),
            )
        ),
        args_with(
            _REHEARSAL,
            ID,
            required=("id", "rehearsal_on", "starts_at", "ends_at", "called_by"),
        ),
    ),
    (
        "list",
        "list production rehearsals",
        page_handler(
            lambda a, c, limit, offset: rehearsals.list_rehearsals(
                _conn(c), a.id, limit=limit, offset=offset
            ),
            ("id", "rehearsal_on", "starts_at", "ends_at", "venue", "focus"),
        ),
        id_paging,
    ),
    (
        "between",
        "rehearsals in a window",
        lambda a, c: list_result(
            rehearsals.rehearsals_between(
                _conn(c), since=a.since, until=a.until
            ),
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
        WINDOW_ARGS,
    ),
)
