"""Recording consents: scopes, withdrawal, coverage."""

from __future__ import annotations

import sqlite3

from tests.conftest import act, make_person, refuses

from promptbook.productions import Production
from promptbook.recording_consents import (
    grant_recording_consent,
    recording_consent_summary,
    withdraw_recording_consent,
)


def test_recording_consent_summary(db: sqlite3.Connection, show: Production) -> None:
    ada = make_person(db)
    consent = act(
        grant_recording_consent,
        db,
        show.id,
        ada.id,
        granted_on="2027-02-20",
        scope="archive",
        expires_on="2028-02-20",
    )
    refuses(
        "consent_granted",
        grant_recording_consent,
        db,
        show.id,
        ada.id,
        granted_on="2027-02-21",
        scope="archive",
    )
    refuses(
        "consent_scope",
        grant_recording_consent,
        db,
        show.id,
        ada.id,
        granted_on="2027-02-21",
        scope="social",
    )
    refuses(
        "consent_window",
        grant_recording_consent,
        db,
        show.id,
        ada.id,
        granted_on="2027-02-21",
        scope="broadcast",
        expires_on="2027-02-01",
    )
    summary = recording_consent_summary(db, show.id)
    assert summary["granted"] == 1
    assert summary["by_scope"]["archive"] == 1
    assert summary["people_covered"] == 1
    act(withdraw_recording_consent, db, consent.id)
    refuses("consent_not_granted", withdraw_recording_consent, db, consent.id)
    after = recording_consent_summary(db, show.id)
    assert after["granted"] == 0
    assert after["granted_bp"] == 0
