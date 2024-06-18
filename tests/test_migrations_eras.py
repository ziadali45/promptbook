"""Migration era modules: contiguity and size caps."""

from __future__ import annotations

from pathlib import Path

from promptbook import (
    migrations_audience,
    migrations_company,
    migrations_finance,
    migrations_foundation,
    migrations_people_touring,
    migrations_production,
    migrations_technical,
)
from promptbook.migrations import MIGRATIONS

ERA_MODULES = (
    migrations_foundation,
    migrations_production,
    migrations_people_touring,
    migrations_finance,
    migrations_audience,
    migrations_technical,
    migrations_company,
)


def test_migration_versions_are_contiguous_from_one() -> None:
    versions = [version for version, _name, _stmts in MIGRATIONS]
    assert versions == list(range(1, 40))
    assert all(statements for _v, _n, statements in MIGRATIONS)
    assert all(name.strip() for _v, name, _s in MIGRATIONS)


def test_era_modules_stay_within_size_cap() -> None:
    for module in ERA_MODULES:
        path = Path(module.__file__ or "")
        lines = path.read_text(encoding="utf-8").splitlines()
        assert len(lines) <= 330, path.name
