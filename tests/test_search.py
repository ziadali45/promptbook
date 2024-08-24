"""Cross-register search."""

from __future__ import annotations

import sqlite3

from conftest import act, make_person, make_production, raises_code
from promptbook.media import create_asset
from promptbook.search import search_registers, search_summary
from promptbook.sponsors import create_sponsor
from promptbook.vehicles import create_vehicle


def test_search_across_registers(db: sqlite3.Connection) -> None:
    make_production(db, code="PROD-HARBOR", title="Harbor Lights")
    make_person(db, code="PER-HARBOR", name="Harbor Quinn")
    act(create_sponsor, db, code="SP-HARBOR", name="Harbor Bank")
    act(create_vehicle, db, code="VAN-HARBOR", label="Harbor runner")
    act(create_asset, db, code="IMG-HARBOR", title="Harbor still")
    hits = search_registers(db, "harbor")
    registers = {hit["register"] for hit in hits}
    assert registers == {"production", "person", "sponsor", "vehicle", "media_asset"}
    assert all(hit["rank"] == 0 for hit in hits)
    label_hits = search_registers(db, "Lights")
    assert label_hits[0]["register"] == "production"
    assert label_hits[0]["rank"] == 1


def test_search_summary_and_guards(db: sqlite3.Connection) -> None:
    make_production(db, code="PROD-EMBER", title="Ember Days")
    summary = search_summary(db, "ember")
    by_register = {row["register"]: row["hits"] for row in summary}
    assert by_register["production"] == 1
    assert by_register["venue"] == 0
    with raises_code("search_term_short"):
        search_registers(db, "e")
    with raises_code("search_limit_invalid"):
        search_registers(db, "ember", limit=0)
    assert search_registers(db, "100%") == []
