"""Import, export, backup, and audit queries.

Only allowlisted tables move, and only allowlisted
columns within them. Import isolates each row behind a
savepoint: one bad row is reported, never silently
skipped, and never takes the good rows down with it.
"""

from __future__ import annotations

import csv
import hashlib
import io
import json
import sqlite3
from typing import Any

from promptbook.errors import PromptbookError, conflict, validation
from promptbook.store import (
    Conn,
    Stamp,
    audit_event,
    insert_row,
    integrity_ok,
    mutation,
    query_dicts,
    schema_version,
)
from promptbook.tables import TABLES

EXPORTABLE = tuple(name for name in TABLES if name != "audit_log")


def _table(name: str) -> tuple[str, ...]:
    if name not in EXPORTABLE:
        raise validation("table_unknown", f"table {name} is not exportable")
    return TABLES[name]


def export_rows(conn: Conn, table: str) -> list[dict[str, Any]]:
    columns = _table(table)
    return query_dicts(
        conn,
        f"SELECT {', '.join(columns)} FROM {table} ORDER BY id",
        (),
    )
