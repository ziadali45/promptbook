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


def _clean_row(table: str, columns: tuple[str, ...], row: Any, stamp: str) -> dict[str, Any]:
    if not isinstance(row, dict):
        raise validation("import_row_invalid", "each import row is an object")
    unknown = sorted(set(row) - set(columns))
    if unknown:
        raise validation("import_column_unknown", f"unknown columns for {table}: {unknown}")
    cleaned = {key: value for key, value in row.items() if value is not None}
    for field in ("created_at", "updated_at"):
        if field in columns:
            cleaned.setdefault(field, stamp)
    if not cleaned:
        raise validation("import_row_empty", "an import row carries no values")
    return cleaned


def import_rows(
    conn: Conn,
    table: str,
    rows: list[Any],
    *,
    actor: str,
    now: Stamp = None,
) -> dict[str, Any]:
    """Insert rows one savepoint at a time, reporting failures."""
    columns = _table(table)
    imported: list[int] = []
    errors: list[dict[str, Any]] = []
    with mutation(conn, actor, now) as (who, stamp):
        for index, row in enumerate(rows):
            try:
                with mutation(conn, who, stamp):
                    cleaned = _clean_row(table, columns, row, stamp)
                    imported.append(insert_row(conn, table, cleaned))
            except (PromptbookError, sqlite3.IntegrityError) as exc:
                code = exc.code if isinstance(exc, PromptbookError) else "import_row_rejected"
                errors.append({"row": index, "code": code, "message": str(exc)})
        audit_event(
            conn,
            who,
            stamp,
            "import",
            table,
            None,
            f"imported={len(imported)} errors={len(errors)}",
        )
    return {"table": table, "imported": imported, "errors": errors}


def render_json(rows: list[dict[str, Any]]) -> str:
    return json.dumps(rows, indent=2, sort_keys=True) + "\n"


def parse_json(text: str) -> list[Any]:
    try:
        data = json.loads(text)
    except json.JSONDecodeError as exc:
        raise validation("import_json_invalid", f"invalid JSON: {exc.msg}") from exc
    if not isinstance(data, list):
        raise validation("import_json_invalid", "import JSON is a list of rows")
    return data


def render_csv(table: str, rows: list[dict[str, Any]]) -> str:
    columns = _table(table)
    buffer = io.StringIO()
    writer = csv.DictWriter(buffer, fieldnames=list(columns))
    writer.writeheader()
    for row in rows:
        writer.writerow({column: row.get(column, "") for column in columns})
    return buffer.getvalue()


def parse_csv(table: str, text: str) -> list[dict[str, Any]]:
    columns = _table(table)
    reader = csv.DictReader(io.StringIO(text))
    if reader.fieldnames is None:
        raise validation("import_csv_invalid", "import CSV needs a header row")
    unknown = sorted(set(reader.fieldnames) - set(columns))
    if unknown:
        raise validation(
            "import_column_unknown", f"unknown columns for {table}: {unknown}"
        )
    rows: list[dict[str, Any]] = []
    for raw in reader:
        rows.append(
            {key: value for key, value in raw.items() if value not in ("", None)}
        )
    return rows
