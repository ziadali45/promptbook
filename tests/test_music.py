"""Music works and royalty usages."""

from __future__ import annotations

import sqlite3

from conftest import CliRunner, act, make_performance, make_production, raises_code
from promptbook.music import (
    create_work,
    list_usages,
    record_usage,
    royalties_by_production,
    royalty_for,
    set_usage_status,
    set_work_active,
    unpaid_royalties,
)


def test_royalty_arithmetic_floors_to_cents() -> None:
    assert royalty_for(100000, 250) == 2500
    assert royalty_for(999, 333) == 33
    assert royalty_for(0, 500) == 0
