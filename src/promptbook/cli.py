"""Promptbook command line interface."""

from __future__ import annotations

import argparse
from typing import Any

from promptbook import __version__, people, productions, rehearsals
from promptbook.cli_casting import CASTING_LEAVES, CASTING_REPORT_LEAVES, ROLE_LEAVES
from promptbook.health import health_report
from promptbook.observability import metrics_text
from promptbook.cli_core import (
    ACTIVE,
    CODE,
    ID,
    NAME,
    NOTES,
    WINDOW_ARGS,
    ArgSpec,
    Leaf,
    active_leaf,
    actor_call,
    args_with,
    flag_value,
    id_paging,
    list_args,
    list_result,
    page_handler,
    record_handler,
    register_group,
    run,
    show_leaf,
    spec_values,
    update_leaf,
)
from promptbook.cli_core import require_conn as _conn
from promptbook.store import init_db

# fmt: off
_PRODUCTION: tuple[ArgSpec, ...] = (
    CODE, ("title", "text", None),
    ("playwright", "text", None), NOTES)
_production_list = page_handler(
    lambda a, c, limit, offset: productions.list_productions(
        _conn(c), active=flag_value(a.active), status=a.status,
        limit=limit, offset=offset),
    ("id", "code", "title", "status", "opens_on", "closes_on",
     "active"))


def _production_list_args(parser: Any) -> None:
    list_args((ACTIVE,))(parser)
    parser.add_argument("--status", choices=productions.STATUSES)


_PRODUCTION_LEAVES: tuple[Leaf, ...] = (
    ("add", "add a production", record_handler(
        lambda a, c: actor_call(
            productions.create_production, c,
            opens_on=a.opens_on, closes_on=a.closes_on,
            **spec_values(a, _PRODUCTION))),
     args_with((*_PRODUCTION, ("opens_on", "text", None),
                ("closes_on", "text", None)),
               required=("code", "title"))),
    ("list", "list productions", _production_list,
     _production_list_args),
    show_leaf("show", "production", productions.get_production),
    update_leaf("update", "a production", _PRODUCTION,
                productions.update_production),
    active_leaf("set-active", "a production",
                productions.set_production_active),
    ("status", "set production status", record_handler(
        lambda a, c: actor_call(
            productions.set_production_status, c, a.id,
            status=a.status)),
     args_with((("status", "choice", productions.STATUSES),), ID,
               required=("status",))),
    ("opening", "productions opening in a window",
     lambda a, c: list_result(
         productions.opening_between(_conn(c), since=a.since,
                                     until=a.until),
         ("production_id", "code", "title", "status",
          "opens_on", "closes_on")), WINDOW_ARGS),
    ("summary", "production summary by status",
     lambda a, c: list_result(
         productions.status_summary(_conn(c)),
         ("status", "productions")), args_with(())),
)
# fmt: on


# fmt: off
_PERSON: tuple[ArgSpec, ...] = (
    CODE, NAME, ("kind", "choice", people.KINDS),
    ("email", "text", None), ("phone", "text", None), NOTES)
_person_list = page_handler(
    lambda a, c, limit, offset: people.list_people(
        _conn(c), active=flag_value(a.active), kind=a.kind,
        limit=limit, offset=offset),
    ("id", "code", "name", "kind", "email", "active"))


def _person_list_args(parser: Any) -> None:
    list_args((ACTIVE,))(parser)
    parser.add_argument("--kind", choices=people.KINDS)


_PEOPLE_LEAVES: tuple[Leaf, ...] = (
    ("add", "add a person", record_handler(
        lambda a, c: actor_call(people.create_person, c,
                                **spec_values(a, _PERSON))),
     args_with(_PERSON, required=("code", "name"))),
    ("list", "list people", _person_list, _person_list_args),
    show_leaf("show", "person", people.get_person),
    update_leaf("update", "a person", _PERSON,
                people.update_person),
    active_leaf("set-active", "a person",
                people.set_person_active),
    ("summary", "people summary by kind",
     lambda a, c: list_result(
         people.kind_summary(_conn(c)), ("kind", "people")),
     args_with(())),
)

_REHEARSAL_LEAVES: tuple[Leaf, ...] = (
    ("schedule", "schedule a rehearsal", record_handler(
        lambda a, c: actor_call(
            rehearsals.schedule_rehearsal, c, a.id,
            rehearsal_on=a.rehearsal_on, starts_at=a.starts_at,
            ends_at=a.ends_at, venue=a.venue,
            called_by=a.called_by, focus=a.focus,
            notes=a.notes)),
     args_with((("rehearsal_on", "text", None),
                ("starts_at", "text", None),
                ("ends_at", "text", None),
                ("venue", "text", None),
                ("called_by", "text", None),
                ("focus", "text", None), NOTES), ID,
               required=("rehearsal_on", "starts_at", "ends_at",
                         "called_by"))),
    ("list", "list production rehearsals", page_handler(
        lambda a, c, limit, offset: rehearsals.list_rehearsals(
            _conn(c), a.id, limit=limit, offset=offset),
        ("id", "rehearsal_on", "starts_at", "ends_at", "venue",
         "focus")), id_paging),
    ("between", "rehearsals in a window",
     lambda a, c: list_result(
         rehearsals.rehearsals_between(_conn(c), since=a.since,
                                       until=a.until),
         ("rehearsal_id", "production_code", "rehearsal_on",
          "starts_at", "ends_at", "venue", "focus")),
     WINDOW_ARGS),
)
# fmt: on


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="promptbook", description="Operations management for theatre companies"
    )
    parser.add_argument("--database", default="promptbook.db", help="SQLite database path")
    subparsers = parser.add_subparsers(dest="command", required=True)
    init_parser = subparsers.add_parser("init", help="initialise the database")
    init_parser.set_defaults(handler=lambda a, c: {"database": a.database, "initialised": True})
    for name in ("healthcheck", "health"):
        health_parser = subparsers.add_parser(name, help="report database health")
        health_parser.set_defaults(handler=lambda a, c: health_report(_conn(c)))
    version_parser = subparsers.add_parser("version", help="print the Promptbook version")
    version_parser.set_defaults(handler=lambda a, c: {"version": __version__})
    metrics_parser = subparsers.add_parser("metrics", help="print Prometheus metrics")
    metrics_parser.set_defaults(handler=lambda a, c: {"metrics": metrics_text()})
    register_group(
        subparsers,
        "productions",
        "production management",
        "productions_command",
        _PRODUCTION_LEAVES,
    )
    register_group(subparsers, "people", "people register", "people_command", _PEOPLE_LEAVES)
    register_group(
        subparsers, "rehearsals", "rehearsal scheduling", "rehearsals_command", _REHEARSAL_LEAVES
    )
    register_group(subparsers, "roles", "role register", "roles_command", ROLE_LEAVES)
    register_group(
        subparsers,
        "castings",
        "casting assignments",
        "castings_command",
        CASTING_LEAVES + CASTING_REPORT_LEAVES,
    )
    return parser


def _connect(path: str) -> Any:
    return init_db(path)


def main(argv: list[str] | None = None) -> int:
    return run(argv, build_parser(), _connect)


if __name__ == "__main__":
    raise SystemExit(main())
