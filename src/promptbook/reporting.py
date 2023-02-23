"""Shared reporting seams: grouped counts over registers.

Several families report ``COUNT(*)`` grouped by a status
or kind field over active rows. Identifiers come only
from the closed TABLES allowlist; values are bound.
"""

from __future__ import annotations

from typing import Any

from promptbook.errors import validation
from promptbook.store import Conn, query_dicts
from promptbook.tables import TABLES


def grouped_count(
    conn: Conn,
    table: str,
    group_field: str,
    label: str,
    *,
    active_only: bool = True,
    scope_field: str | None = None,
    scope_value: Any = None,
) -> list[dict[str, Any]]:
    allowed = TABLES.get(table, ())
    for identifier in (group_field, scope_field):
        if identifier is not None and identifier not in allowed:
            raise validation(
                "unknown_column", f"unknown column {identifier} for {table}"
            )
    clauses: list[str] = []
    params: list[Any] = []
    if active_only and "active" in allowed:
        clauses.append("active = 1")
    if scope_field is not None:
        clauses.append(f"{scope_field} = ?")
        params.append(scope_value)
    where = f" WHERE {' AND '.join(clauses)}" if clauses else ""
    return query_dicts(
        conn,
        f"""
        SELECT {group_field}, COUNT(*) AS {label}
        FROM {table}{where}
        GROUP BY {group_field}
        ORDER BY {label} DESC, {group_field}
        """,
        tuple(params),
    )
