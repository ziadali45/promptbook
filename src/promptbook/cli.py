"""Promptbook command line interface."""

from __future__ import annotations

import argparse
from typing import Any

from promptbook import __version__
from promptbook.cli_calls import CALL_LEAVES, CALL_REPORT_LEAVES
from promptbook.cli_casting import CASTING_LEAVES, CASTING_REPORT_LEAVES, ROLE_LEAVES
from promptbook.cli_core import register_group, run
from promptbook.cli_core import require_conn as _conn
from promptbook.cli_inventory import (
    COSTUME_LEAVES,
    FITTING_LEAVES,
    PROP_LEAVES,
    PROP_REPORT_LEAVES,
)
from promptbook.cli_productions import PEOPLE_LEAVES, PRODUCTION_LEAVES, REHEARSAL_LEAVES
from promptbook.cli_scenes import ITEM_LEAVES, ITEM_REPORT_LEAVES, SCENE_LEAVES
from promptbook.cli_ticketing import (
    PERFORMANCE_LEAVES,
    PERFORMANCE_REPORT_LEAVES,
    TICKET_LEAVES,
    TICKET_REPORT_LEAVES,
)
from promptbook.cli_venues import BOOKING_LEAVES, BOOKING_REPORT_LEAVES, VENUE_LEAVES
from promptbook.health import health_report
from promptbook.observability import metrics_text
from promptbook.store import init_db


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
        PRODUCTION_LEAVES,
    )
    register_group(subparsers, "people", "people register", "people_command", PEOPLE_LEAVES)
    register_group(
        subparsers, "rehearsals", "rehearsal scheduling", "rehearsals_command", REHEARSAL_LEAVES
    )
    register_group(subparsers, "roles", "role register", "roles_command", ROLE_LEAVES)
    register_group(
        subparsers, "calls", "rehearsal calls", "calls_command", CALL_LEAVES + CALL_REPORT_LEAVES
    )
    register_group(subparsers, "scenes", "scene breakdown", "scenes_command", SCENE_LEAVES)
    register_group(
        subparsers,
        "actions",
        "action items",
        "actions_command",
        ITEM_LEAVES + ITEM_REPORT_LEAVES,
    )
    register_group(
        subparsers,
        "castings",
        "casting assignments",
        "castings_command",
        CASTING_LEAVES + CASTING_REPORT_LEAVES,
    )
    register_group(subparsers, "venues", "venue register", "venues_command", VENUE_LEAVES)
    register_group(
        subparsers,
        "bookings",
        "venue bookings",
        "bookings_command",
        BOOKING_LEAVES + BOOKING_REPORT_LEAVES,
    )
    register_group(
        subparsers,
        "props",
        "prop register",
        "props_command",
        PROP_LEAVES + PROP_REPORT_LEAVES,
    )
    register_group(
        subparsers,
        "costumes",
        "costume register",
        "costumes_command",
        COSTUME_LEAVES,
    )
    register_group(
        subparsers,
        "fittings",
        "costume fittings",
        "fittings_command",
        FITTING_LEAVES,
    )
    register_group(
        subparsers,
        "performances",
        "performance scheduling",
        "performances_command",
        PERFORMANCE_LEAVES + PERFORMANCE_REPORT_LEAVES,
    )
    register_group(
        subparsers,
        "tickets",
        "ticketing and box office",
        "tickets_command",
        TICKET_LEAVES + TICKET_REPORT_LEAVES,
    )
    return parser


def _connect(path: str) -> Any:
    return init_db(path)


def main(argv: list[str] | None = None) -> int:
    return run(argv, build_parser(), _connect)


if __name__ == "__main__":
    raise SystemExit(main())
