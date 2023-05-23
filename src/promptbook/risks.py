"""Risk register and decision log for a production."""

from __future__ import annotations

from dataclasses import dataclass

from promptbook.family import Family, TimestampedRecord
from promptbook.productions import get_production
from promptbook.transitions import status_setter
from promptbook.validation import FieldSpec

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
