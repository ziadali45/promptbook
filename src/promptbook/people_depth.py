"""People depth: availability, skills, contacts, training."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from promptbook.errors import conflict
from promptbook.family import Family, TimestampedRecord
from promptbook.people import get_person
from promptbook.store import Conn, Stamp, query_dicts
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
