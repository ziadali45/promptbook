"""Cross-register text search.

One term searched across the registers a company member
actually reaches for: productions, people, venues,
sponsors, vehicles, and media assets. Matching is a bound
LIKE parameter, never string-built SQL, and every hit
carries its register so the CLI can group results.
"""

from __future__ import annotations

from typing import Any

from promptbook.errors import validation
from promptbook.store import Conn, query_dicts

_REGISTERS: tuple[tuple[str, str, str, str], ...] = (
    ("production", "productions", "code", "title"),
    ("person", "people", "code", "name"),
    ("venue", "venues", "code", "name"),
    ("sponsor", "sponsors", "code", "name"),
    ("vehicle", "vehicles", "code", "label"),
    ("media_asset", "media_assets", "code", "title"),
)


def _pattern(term: str) -> str:
    cleaned = term.strip()
    if len(cleaned) < 2:
        raise validation("search_term_short", "search term needs two characters")
    escaped = cleaned.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
    return f"%{escaped}%"


def search_registers(conn: Conn, term: str, *, limit: int = 20) -> list[dict[str, Any]]:
    """Hits per register, code matches ranked before label matches."""
    pattern = _pattern(term)
    if limit < 1 or limit > 100:
        raise validation("search_limit_invalid", "limit must be 1..100")
    hits: list[dict[str, Any]] = []
    for register, table, code_col, label_col in _REGISTERS:
        rows = query_dicts(
            conn,
            f"""
            SELECT id, {code_col} AS code, {label_col} AS label,
                   CASE WHEN {code_col} LIKE ? ESCAPE '\\'
                        THEN 0 ELSE 1 END AS rank
            FROM {table}
            WHERE {code_col} LIKE ? ESCAPE '\\'
               OR {label_col} LIKE ? ESCAPE '\\'
            ORDER BY rank, {code_col} LIMIT ?
            """,
            (pattern, pattern, pattern, limit),
        )
        for row in rows:
            hits.append({"register": register, **row})
    hits.sort(key=lambda hit: (int(hit["rank"]), str(hit["register"]), str(hit["code"])))
    return hits


def search_summary(conn: Conn, term: str) -> list[dict[str, Any]]:
    """Hit counts per register for one term, zeroes included."""
    hits = search_registers(conn, term, limit=100)
    counts = {register: 0 for register, *_ in _REGISTERS}
    for hit in hits:
        counts[str(hit["register"])] += 1
    return [{"register": register, "hits": counts[register]} for register, *_ in _REGISTERS]
