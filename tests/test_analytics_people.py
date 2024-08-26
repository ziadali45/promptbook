"""People analytics reports."""

from __future__ import annotations

import sqlite3

from conftest import make_person, make_production, raises_code, seed_row
from promptbook.analytics_people import (
    assignment_load,
    attendance_by_person,
    availability_pressure,
    contract_fees_by_person,
    emergency_contact_coverage,
    rehearsal_load,
    skills_coverage,
    training_expiry_by_course,
)
from promptbook.analytics_workforce import (
    contract_expiry_horizon,
    cover_depth_by_production,
    late_arrival_rate,
    skill_level_mix,
)


def _call(db: sqlite3.Connection, person: int, on: str, status: str) -> None:
    production = make_production(db, code=f"PROD-{on}", title=on)
    rehearsal = seed_row(
        db,
        "rehearsals",
        production_id=production.id,
        rehearsal_on=on,
        starts_at="10:00",
        ends_at="13:00",
        called_by="sam",
    )
    seed_row(db, "rehearsal_calls", rehearsal_id=rehearsal, person_id=person, status=status)


def test_attendance_share(db: sqlite3.Connection) -> None:
    person = make_person(db)
    _call(db, person.id, "2027-03-01", "attended")
    _call(db, person.id, "2027-03-02", "late")
    _call(db, person.id, "2027-03-03", "absent")
    _call(db, person.id, "2027-04-01", "absent")
    rows = attendance_by_person(db, since="2027-03-01", until="2027-03-31")
    assert rows[0]["calls"] == 3
    assert rows[0]["attendance_bp"] == 6666
    with raises_code("limit_invalid"):
        attendance_by_person(db, since="2027-03-01", until="2027-03-31", limit=0)


def test_contract_fees_by_person(db: sqlite3.Connection) -> None:
    person = make_person(db)
    for kind, fee, status in (("session", 5000, "active"), ("weekly", 7000, "signed")):
        seed_row(
            db,
            "contracts",
            person_id=person.id,
            kind=kind,
            fee_cents=fee,
            status=status,
            starts_on="2027-03-01",
            ends_on="2027-03-20",
        )
    seed_row(db, "contracts", person_id=person.id, kind="buyout", fee_cents=99, status="draft")
    rows = contract_fees_by_person(db)
    assert rows[0]["contracts"] == 2
    assert rows[0]["fees_cents"] == 12000
    assert rows[0]["fee_share_bp"] == 10000


def test_skills_coverage(db: sqlite3.Connection) -> None:
    ada = make_person(db)
    bob = make_person(db, code="PER-BOB", name="Bob")
    seed_row(db, "person_skills", person_id=ada.id, skill="rigging", level="expert")
    seed_row(db, "person_skills", person_id=bob.id, skill="rigging", level="learning")
    seed_row(db, "person_skills", person_id=ada.id, skill="singing", level="competent")
    rows = skills_coverage(db)
    assert rows[0]["skill"] == "rigging"
    assert rows[0]["people"] == 2
    assert rows[0]["experts"] == 1
    assert rows[0]["coverage_bp"] == 10000


def test_training_expiry(db: sqlite3.Connection) -> None:
    person = make_person(db)
    for completed, expires in (
        ("2026-01-01", "2027-01-01"),
        ("2027-01-01", "2027-04-01"),
        ("2027-01-01", None),
    ):
        seed_row(
            db,
            "training_records",
            person_id=person.id,
            course="first aid",
            completed_on=completed,
            expires_on=expires,
        )
    rows = training_expiry_by_course(db, as_of="2027-03-01")
    assert rows[0]["lapsed"] == 1
    assert rows[0]["expiring_soon"] == 1
    assert rows[0]["current_records"] == 1


def test_availability_pressure(db: sqlite3.Connection) -> None:
    person = make_person(db)
    seed_row(
        db,
        "availability",
        person_id=person.id,
        kind="unavailable",
        starts_on="2027-03-05",
        ends_on="2027-03-09",
    )
    pressure = availability_pressure(db, since="2027-03-01", until="2027-03-31")
    assert pressure[0]["unavailable_days"] == 5
    assert pressure[0]["pressure_bp"] == 10000


def test_emergency_contact_coverage(db: sqlite3.Connection) -> None:
    ada = make_person(db)
    make_person(db, code="PER-BOB", name="Bob")
    seed_row(
        db,
        "emergency_contacts",
        person_id=ada.id,
        name="Mum",
        phone="555",
        is_primary=1,
    )
    coverage = emergency_contact_coverage(db)
    assert coverage[0]["covered"] == 1
    assert coverage[0]["uncovered"] == 1
    assert coverage[0]["coverage_bp"] == 5000


def test_rehearsal_load(db: sqlite3.Connection) -> None:
    person = make_person(db)
    _call(db, person.id, "2027-03-01", "attended")
    load = rehearsal_load(db, since="2027-03-01", until="2027-03-31")
    assert load[0]["called_minutes"] == 180
    assert load[0]["called_hours_x10"] == 30


def test_assignment_load(db: sqlite3.Connection) -> None:
    production = make_production(db)
    person = make_person(db, kind="director")
    seed_row(
        db,
        "production_assignments",
        production_id=production.id,
        person_id=person.id,
        responsibility="director",
        fee_cents=9000,
        status="confirmed",
    )
    load = assignment_load(db)
    assert load[0]["assignments"] == 1
    assert load[0]["fees_cents"] == 9000
    assert load[0]["load_bp"] == 10000


def test_contract_expiry_horizon(db: sqlite3.Connection) -> None:
    person = make_person(db)
    seed_row(
        db,
        "contracts",
        person_id=person.id,
        kind="session",
        fee_cents=4000,
        status="active",
        starts_on="2027-02-01",
        ends_on="2027-03-20",
    )
    horizon = contract_expiry_horizon(db, as_of="2027-03-01", horizon_days=60)
    assert horizon[0]["contracts"] == 1
    assert horizon[0]["fee_share_bp"] == 10000


def test_cover_depth_counts_only_accepted_covers(db: sqlite3.Connection) -> None:
    show = make_production(db, code="PROD-COVER", title="Cover Show")
    lead = seed_row(
        db,
        "roles",
        production_id=show.id,
        code="ROLE-LEAD",
        name="Lead",
        kind="principal",
        billing_order=1,
    )
    seed_row(
        db,
        "roles",
        production_id=show.id,
        code="ROLE-SIDE",
        name="Side",
        kind="supporting",
        billing_order=2,
    )
    understudy = make_person(db, code="PER-UNDER", name="Uma Under")
    seed_row(
        db,
        "castings",
        role_id=lead,
        person_id=understudy.id,
        status="accepted",
        is_cover=1,
        fee_cents=9000,
    )
    depth = cover_depth_by_production(db)
    assert depth[0]["roles"] == 2
    assert depth[0]["covered_roles"] == 1
    assert depth[0]["cover_bp"] == 5000


def test_late_arrival_rate(db: sqlite3.Connection) -> None:
    tardy = make_person(db, code="PER-LATE", name="Lena Late")
    drama = make_production(db, code="PROD-LATE", title="Late Show")
    for day, status in (
        ("2027-03-02", "late"),
        ("2027-03-03", "late"),
        ("2027-03-04", "attended"),
        ("2027-03-05", "attended"),
    ):
        rehearsal = seed_row(
            db,
            "rehearsals",
            production_id=drama.id,
            rehearsal_on=day,
            starts_at="10:00",
            ends_at="13:00",
            called_by="sam",
        )
        seed_row(db, "rehearsal_calls", rehearsal_id=rehearsal, person_id=tardy.id, status=status)
    latecomers = late_arrival_rate(db, since="2027-03-01", until="2027-03-31")
    assert latecomers[0]["late"] == 2
    assert latecomers[0]["late_bp"] == 5000


def test_skill_level_mix(db: sqlite3.Connection) -> None:
    expert = make_person(db, code="PER-EXP", name="Eve Expert")
    novice = make_person(db, code="PER-NOV", name="Ned Novice")
    for person, skill, level in (
        (expert.id, "rigging", "expert"),
        (expert.id, "lighting", "expert"),
        (expert.id, "sound", "expert"),
        (novice.id, "rigging", "learning"),
    ):
        seed_row(db, "person_skills", person_id=person, skill=skill, level=level)
    levels = skill_level_mix(db)
    assert levels[0]["level"] == "expert"
    assert levels[0]["record_share_bp"] == 7500
    assert levels[0]["distinct_skills"] == 3
