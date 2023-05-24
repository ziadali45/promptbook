"""Risk register and decision log for a production."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from promptbook.family import Family, TimestampedRecord
from promptbook.people import get_person
from promptbook.productions import get_production
from promptbook.store import Conn, Stamp, query_dicts
from promptbook.timeutil import parse_date
from promptbook.transitions import status_setter
from promptbook.validation import FieldSpec, clean_fields, require_present

STATUSES = ("open", "mitigating", "closed", "realised")
TRANSITIONS = {
    "open": ("mitigating", "closed", "realised"),
    "mitigating": ("closed", "realised", "open"),
    "closed": ("open",),
    "realised": ("closed",),
}


@dataclass(frozen=True)
class Risk(TimestampedRecord):
    production_id: int
    title: str
    likelihood: int
    impact: int
    status: str
    mitigation: str
    owner_id: int | None
    notes: str

    @property
    def score(self) -> int:
        return self.likelihood * self.impact


_RISKS = Family("risks", Risk, "risk")
_SPECS: dict[str, FieldSpec] = {
    "title": ("text", 200),
    "likelihood": ("int", (1, 5, False)),
    "impact": ("int", (1, 5, False)),
    "mitigation": ("optional_text", 500),
    "notes": ("optional_text", 500),
}

get_risk = _RISKS.get
list_risks = _RISKS.child_lister(
    get_production, "production_id", "impact", status_choices=STATUSES
)
update_risk = _RISKS.updater(_SPECS)
set_risk_status = status_setter("risks", "risk", get_risk, STATUSES, TRANSITIONS)


def create_risk(
    conn: Conn,
    production_id: int,
    *,
    actor: str,
    owner_id: int | None = None,
    now: Stamp = None,
    **values: Any,
) -> Risk:
    get_production(conn, production_id)
    if owner_id is not None:
        get_person(conn, owner_id)
    cleaned = clean_fields(values, _SPECS, partial=False)
    require_present(cleaned, "risk", "title")
    cleaned["likelihood"] = cleaned.get("likelihood") or 3
    cleaned["impact"] = cleaned.get("impact") or 3
    row = {
        **cleaned,
        "production_id": production_id,
        "status": "open",
        "owner_id": owner_id,
    }
    return _RISKS.create(conn, row, actor, now)


def top_risks(conn: Conn, production_id: int) -> list[dict[str, Any]]:
    """Open risks by score (likelihood x impact), worst first."""
    get_production(conn, production_id)
    return query_dicts(
        conn,
        """
        SELECT r.id AS risk_id, r.title, r.likelihood, r.impact,
               r.likelihood * r.impact AS score, r.status,
               r.mitigation, p.name AS owner_name
        FROM risks r
        LEFT JOIN people p ON p.id = r.owner_id
        WHERE r.production_id = ? AND r.status IN ('open', 'mitigating')
        ORDER BY score DESC, r.impact DESC, r.title
        """,
        (production_id,),
    )


@dataclass(frozen=True)
class Decision(TimestampedRecord):
    production_id: int
    decided_on: str
    decision: str
    decided_by: str
    rationale: str
    notes: str


_DECISIONS = Family("decisions", Decision, "decision")
_DECISION_SPECS: dict[str, FieldSpec] = {
    "decision": ("text", 300),
    "decided_by": ("text", 120),
    "rationale": ("optional_text", 500),
    "notes": ("optional_text", 500),
}

get_decision = _DECISIONS.get
list_decisions = _DECISIONS.child_lister(get_production, "production_id", "decided_on")
update_decision = _DECISIONS.updater(_DECISION_SPECS)


def create_decision(
    conn: Conn,
    production_id: int,
    *,
    actor: str,
    decided_on: str,
    now: Stamp = None,
    **values: Any,
) -> Decision:
    get_production(conn, production_id)
    cleaned = clean_fields(values, _DECISION_SPECS, partial=False)
    require_present(cleaned, "decision", "decision", "decided_by")
    row = {
        **cleaned,
        "production_id": production_id,
        "decided_on": parse_date("decided_on", decided_on).isoformat(),
    }
    return _DECISIONS.create(conn, row, actor, now)
