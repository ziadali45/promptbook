"""People depth: availability, skills, contacts, training."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from promptbook.errors import conflict
from promptbook.family import Family, TimestampedRecord
from promptbook.people import get_person
from promptbook.store import Conn, Stamp, mutation, query_dicts, update_row
from promptbook.timeutil import parse_date, parse_window
from promptbook.validation import FieldSpec, clean_fields

AVAILABILITY_KINDS = ("available", "unavailable", "preferred_off")


@dataclass(frozen=True)
class Availability(TimestampedRecord):
    person_id: int
    kind: str
    starts_on: str
    ends_on: str
    notes: str


_AVAILABILITY = Family("availability", Availability, "availability")
_AVAILABILITY_SPECS: dict[str, FieldSpec] = {
    "kind": ("choice", AVAILABILITY_KINDS),
    "notes": ("optional_text", 500),
}

get_availability = _AVAILABILITY.get
list_availability = _AVAILABILITY.child_lister(get_person, "person_id", "starts_on")
update_availability = _AVAILABILITY.updater(_AVAILABILITY_SPECS)



def create_availability(
    conn: Conn,
    person_id: int,
    *,
    actor: str,
    starts_on: str,
    ends_on: str,
    now: Stamp = None,
    **values: Any,
) -> Availability:
    get_person(conn, person_id)
    start, end = parse_window(starts_on, ends_on)
    cleaned = clean_fields(values, _AVAILABILITY_SPECS, partial=False)
    kind = cleaned.get("kind") or "unavailable"
    clash = conn.execute(
        """
        SELECT id FROM availability
        WHERE person_id = ? AND kind = ?
          AND starts_on <= ? AND ends_on >= ?
        """,
        (person_id, kind, end.isoformat(), start.isoformat()),
    ).fetchone()
    if clash is not None:
        raise conflict("availability_overlap", "an overlapping window of this kind exists")
    row = {
        **cleaned,
        "person_id": person_id,
        "kind": kind,
        "starts_on": start.isoformat(),
        "ends_on": end.isoformat(),
    }
    return _AVAILABILITY.create(conn, row, actor, now)


def unavailable_on(conn: Conn, *, on: str) -> list[dict[str, Any]]:
    """People marked unavailable on one date."""
    day = parse_date("on", on).isoformat()
    return query_dicts(
        conn,
        """
        SELECT p.code AS person_code, p.name AS person_name,
               a.starts_on, a.ends_on, a.notes
        FROM availability a
        JOIN people p ON p.id = a.person_id
        WHERE a.kind = 'unavailable' AND a.starts_on <= ? AND a.ends_on >= ?
        ORDER BY p.name
        """,
        (day, day),
    )


def availability_conflicts(conn: Conn, person_id: int) -> list[dict[str, Any]]:
    """Rehearsal calls falling inside an unavailable window."""
    get_person(conn, person_id)
    return query_dicts(
        conn,
        """
        SELECT c.id AS call_id, rh.rehearsal_on, pr.code AS production_code,
               a.starts_on, a.ends_on
        FROM rehearsal_calls c
        JOIN rehearsals rh ON rh.id = c.rehearsal_id
        JOIN productions pr ON pr.id = rh.production_id
        JOIN availability a ON a.person_id = c.person_id
          AND a.kind = 'unavailable'
          AND a.starts_on <= rh.rehearsal_on
          AND a.ends_on >= rh.rehearsal_on
        WHERE c.person_id = ?
          AND c.status NOT IN ('absent', 'excused')
        ORDER BY rh.rehearsal_on
        """,
        (person_id,),
    )


SKILL_LEVELS = ("learning", "competent", "experienced", "expert", "trainer")


@dataclass(frozen=True)
class PersonSkill(TimestampedRecord):
    person_id: int
    skill: str
    level: str
    notes: str


_SKILLS = Family("person_skills", PersonSkill, "person_skill")
_SKILL_SPECS: dict[str, FieldSpec] = {
    "skill": ("text", 80),
    "level": ("choice", SKILL_LEVELS),
    "notes": ("optional_text", 500),
}

get_skill = _SKILLS.get
list_skills = _SKILLS.child_lister(get_person, "person_id", "skill")
update_skill = _SKILLS.updater(_SKILL_SPECS)
create_skill = _SKILLS.child_creator(
    get_person,
    "person_id",
    _SKILL_SPECS,
    "skill",
    defaults={"level": "competent"},
)


def people_with_skill(conn: Conn, *, skill: str) -> list[dict[str, Any]]:
    """Active people holding a skill, strongest level first."""
    if not skill or not skill.strip():
        raise conflict("skill_required", "skill is required")
    return query_dicts(
        conn,
        """
        SELECT p.code AS person_code, p.name AS person_name,
               s.level, s.notes
        FROM person_skills s
        JOIN people p ON p.id = s.person_id
        WHERE s.skill = ? AND p.active = 1
        ORDER BY CASE s.level WHEN 'trainer' THEN 0 WHEN 'expert' THEN 1
                 WHEN 'experienced' THEN 2 WHEN 'competent' THEN 3
                 ELSE 4 END, p.name
        """,
        (skill.strip(),),
    )


@dataclass(frozen=True)
class EmergencyContact(TimestampedRecord):
    person_id: int
    name: str
    relationship: str
    phone: str
    is_primary: int
    notes: str


_CONTACTS = Family("emergency_contacts", EmergencyContact, "emergency_contact")
_CONTACT_SPECS: dict[str, FieldSpec] = {
    "name": ("text", 120),
    "relationship": ("optional_text", 80),
    "phone": ("text", 40),
    "is_primary": ("flag", None),
    "notes": ("optional_text", 500),
}

get_contact = _CONTACTS.get
list_contacts = _CONTACTS.child_lister(get_person, "person_id", "is_primary")
update_contact = _CONTACTS.updater(_CONTACT_SPECS)


def create_contact(
    conn: Conn, person_id: int, *, actor: str, now: Stamp = None, **values: Any
) -> EmergencyContact:
    """Add a contact; a new primary demotes the old one."""
    get_person(conn, person_id)
    cleaned = clean_fields(values, _CONTACT_SPECS, partial=False)
    if not cleaned.get("name") or not cleaned.get("phone"):
        raise conflict("emergency_contact_incomplete", "name and phone are required")
    cleaned["is_primary"] = int(cleaned.get("is_primary") or 0)
    with mutation(conn, actor, now):
        if cleaned["is_primary"]:
            rows = conn.execute(
                "SELECT id FROM emergency_contacts"
                " WHERE person_id = ? AND is_primary = 1",
                (person_id,),
            ).fetchall()
            for row in rows:
                update_row(conn, "emergency_contacts", int(row[0]), {"is_primary": 0})
        return _CONTACTS.create(
            conn, {**cleaned, "person_id": person_id}, actor, now
        )


@dataclass(frozen=True)
class TrainingRecord(TimestampedRecord):
    person_id: int
    course: str
    provider: str
    completed_on: str
    expires_on: str | None
    notes: str


_TRAINING = Family("training_records", TrainingRecord, "training_record")
_TRAINING_SPECS: dict[str, FieldSpec] = {
    "course": ("text", 160),
    "provider": ("optional_text", 160),
    "notes": ("optional_text", 500),
}

get_training = _TRAINING.get
list_training = _TRAINING.child_lister(get_person, "person_id", "completed_on")
update_training = _TRAINING.updater(_TRAINING_SPECS)
create_training = _TRAINING.child_creator(
    get_person,
    "person_id",
    _TRAINING_SPECS,
    "course",
    dates=("completed_on", "expires_on"),
    required_dates=("completed_on",),
)


def training_expiring(
    conn: Conn, *, as_of: str, within_days: int = 60
) -> list[dict[str, Any]]:
    """Training expiring soon or already expired, by expiry."""
    if isinstance(within_days, bool) or not 0 <= within_days <= 730:
        raise conflict("within_days_invalid", "within_days must be 0..730")
    day = parse_date("as_of", as_of)
    return query_dicts(
        conn,
        """
        SELECT p.code AS person_code, p.name AS person_name,
               t.course, t.provider, t.completed_on, t.expires_on
        FROM training_records t
        JOIN people p ON p.id = t.person_id
        WHERE t.expires_on IS NOT NULL
          AND t.expires_on <= date(?, '+' || ? || ' days')
          AND p.active = 1
        ORDER BY t.expires_on, p.name
        """,
        (day.isoformat(), within_days),
    )
