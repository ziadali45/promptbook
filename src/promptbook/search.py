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
