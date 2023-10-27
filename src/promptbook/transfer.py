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


def backup_bundle(conn: Conn) -> dict[str, Any]:
    """Every exportable table plus a checksum manifest."""
    tables = {name: export_rows(conn, name) for name in EXPORTABLE}
    canonical = json.dumps(tables, sort_keys=True, separators=(",", ":"))
    return {
        "schema_version": schema_version(conn),
        "integrity_ok": integrity_ok(conn),
        "counts": {name: len(rows) for name, rows in tables.items()},
        "sha256": hashlib.sha256(canonical.encode()).hexdigest(),
        "tables": tables,
    }


def verify_bundle(bundle: Any) -> dict[str, Any]:
    """Recompute a bundle checksum; refuse anything malformed."""
    if not isinstance(bundle, dict) or not isinstance(bundle.get("tables"), dict):
        raise validation("backup_invalid", "a backup bundle carries tables")
    tables = bundle["tables"]
    unknown = sorted(set(tables) - set(EXPORTABLE))
    if unknown:
        raise validation("backup_invalid", f"unknown tables in bundle: {unknown}")
    canonical = json.dumps(tables, sort_keys=True, separators=(",", ":"))
    digest = hashlib.sha256(canonical.encode()).hexdigest()
    if digest != bundle.get("sha256"):
        raise conflict("backup_checksum", "bundle contents fail their checksum")
    return {
        "schema_version": bundle.get("schema_version"),
        "counts": {
            name: len(rows) for name, rows in tables.items() if isinstance(rows, list)
        },
        "sha256": digest,
        "verified": True,
    }


def restore_bundle(
    conn: Conn, bundle: Any, *, actor: str, now: Stamp = None
) -> dict[str, Any]:
    """Import a verified bundle table by table, in name order."""
    verify_bundle(bundle)
    results: dict[str, Any] = {}
    for name in sorted(bundle["tables"]):
        rows = bundle["tables"][name]
        if not isinstance(rows, list):
            raise validation("backup_invalid", f"table {name} is not a row list")
        results[name] = import_rows(conn, name, rows, actor=actor, now=now)
    return {"tables": results}


def audit_trail(
    conn: Conn,
    *,
    actor: str | None = None,
    entity: str | None = None,
    limit: int = 50,
) -> list[dict[str, Any]]:
    if limit < 1 or limit > 500:
        raise validation("paging_invalid", "limit must be 1..500")
    clauses: list[str] = []
    params: list[Any] = []
    if actor is not None:
        clauses.append("actor = ?")
        params.append(actor)
    if entity is not None:
        clauses.append("entity = ?")
        params.append(entity)
    where = f" WHERE {' AND '.join(clauses)}" if clauses else ""
    return query_dicts(
        conn,
        "SELECT id, actor, action, entity, entity_id, detail, created_at"
        f" FROM audit_log{where} ORDER BY id DESC LIMIT ?",
        (*params, limit),
    )
