"""Health reporting for the healthcheck command.

A healthy Promptbook can open its database, the schema is
at a known migration, and SQLite integrity checks pass.
The report is plain data so the CLI prints it as JSON and
container healthchecks branch on the exit code alone.
"""

from __future__ import annotations

from typing import Any

from promptbook import __version__
from promptbook.migrations import MIGRATIONS
from promptbook.store import Conn, integrity_ok, schema_version
from promptbook.tables import TABLES


def health_report(conn: Conn) -> dict[str, Any]:
    version = schema_version(conn)
    latest = MIGRATIONS[-1][0]
    integrity = integrity_ok(conn)
    counts: dict[str, int] = {}
    if version:
        for table in TABLES:
            row = conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()
            counts[table] = int(row[0])
    healthy = bool(version) and version <= latest and integrity
    return {
        "status": "ok" if healthy else "unhealthy",
        "version": __version__,
        "schema_version": version,
        "latest_schema": latest,
        "integrity": "ok" if integrity else "failed",
        "records": counts,
    }
