"""Media assets and usages."""

from __future__ import annotations

import sqlite3

from conftest import act, make_production, raises_code
from promptbook.media import (
    create_asset,
    list_usages,
    production_archive,
    record_usage,
    rights_expiring,
    set_asset_status,
    usage_by_channel,
)


def test_usage_after_rights_lapse_refused(db: sqlite3.Connection) -> None:
    still = act(
        create_asset,
        db,
        code="IMG-001",
        title="Opening night still",
        captured_on="2027-03-01",
        rights_until="2027-12-31",
        creator="Ana",
    )
    use = act(record_usage, db, still.id, channel="web", used_on="2027-06-01")
    assert use.channel == "web"
    with raises_code("media_rights_lapsed"):
        act(record_usage, db, still.id, channel="poster", used_on="2028-01-15")
    assert len(list_usages(db, still.id).items) == 1


def test_retired_asset_and_archive(db: sqlite3.Connection) -> None:
    show = make_production(db, code="PROD-MEDIA", title="Media Show")
    clip = act(
        create_asset,
        db,
        code="VID-001",
        kind="video",
        title="Trailer cut",
        production_id=show.id,
        captured_on="2027-03-05",
    )
    act(set_asset_status, db, clip.id, status="cleared")
    act(
        record_usage,
        db,
        clip.id,
        channel="social",
        used_on="2027-03-10",
        campaign="Spring push",
    )
    archive = production_archive(db, show.id)
    assert archive[0]["uses"] == 1
    assert archive[0]["status"] == "cleared"
    act(set_asset_status, db, clip.id, status="retired")
    with raises_code("media_asset_retired"):
        act(record_usage, db, clip.id, channel="web", used_on="2027-03-12")


def test_rights_expiring_and_channel_mix(db: sqlite3.Connection) -> None:
    poster = act(
        create_asset,
        db,
        code="PST-001",
        kind="poster",
        title="Key art",
        captured_on="2026-11-01",
        rights_until="2027-02-15",
    )
    act(record_usage, db, poster.id, channel="poster", used_on="2027-01-05")
    act(record_usage, db, poster.id, channel="web", used_on="2027-01-06")
    expiring = rights_expiring(db, as_of="2027-01-20")
    assert expiring[0]["code"] == "PST-001"
    assert expiring[0]["days_left"] == 26
    mix = usage_by_channel(db, since="2027-01-01", until="2027-01-31")
    assert {row["channel"] for row in mix} == {"poster", "web"}
    with raises_code("media_rights_window"):
        act(
            create_asset,
            db,
            code="IMG-BAD",
            title="Backwards rights",
            captured_on="2027-05-01",
            rights_until="2027-04-01",
        )
