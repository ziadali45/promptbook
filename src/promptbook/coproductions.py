"""Co-production agreements and partner settlements.

An agreement fixes the partner share of gross in basis
points and any guarantee. Recording a settlement computes
the partner share from the gross and moves the recouped
total with it, so share arithmetic lives in one place.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from promptbook.errors import conflict
from promptbook.family import Family, TimestampedRecord
from promptbook.productions import get_production
from promptbook.store import Conn, Stamp, audit_event, mutation, query_dicts, update_row
from promptbook.transitions import status_setter
from promptbook.validation import FieldSpec, clean_fields, require_present

AGREEMENT_STATUSES = ("negotiating", "signed", "settling", "closed")
AGREEMENT_TRANSITIONS = {
    "negotiating": ("signed", "closed"),
    "signed": ("settling", "closed"),
    "settling": ("closed",),
    "closed": (),
}


@dataclass(frozen=True)
class CoproductionAgreement(TimestampedRecord):
    code: str
    production_id: int
    partner: str
    share_bp: int
    guarantee_cents: int
    recouped_cents: int
    signed_on: str | None
    status: str
    notes: str

    @property
    def guarantee_outstanding_cents(self) -> int:
        return max(self.guarantee_cents - self.recouped_cents, 0)


_AGREEMENTS = Family("coproduction_agreements", CoproductionAgreement, "coproduction_agreement")
_AGREEMENT_SPECS: dict[str, FieldSpec] = {
    "code": ("code", 32),
    "partner": ("text", 200),
    "share_bp": ("int", (0, 10000, False)),
    "guarantee_cents": ("money_cents", (0, 10_000_000_000, False)),
    "notes": ("optional_text", 500),
}
get_agreement = _AGREEMENTS.get
update_agreement = _AGREEMENTS.updater(_AGREEMENT_SPECS, unique_field="code")
list_agreements = _AGREEMENTS.lister("code", {"status": AGREEMENT_STATUSES}, active=False)

negotiate_agreement = _AGREEMENTS.creator(
    _AGREEMENT_SPECS,
    "code",
    "partner",
    defaults={"share_bp": 0, "guarantee_cents": 0, "recouped_cents": 0, "status": "negotiating"},
    active=False,
    dates=("signed_on",),
    refs=(("production_id", get_production),),
    required_refs=("production_id",),
    unique_field="code",
)


def _agreement_guard(
    conn: Conn, agreement: CoproductionAgreement, target: str, extra: dict[str, Any]
) -> None:
    if target == "signed" and agreement.share_bp == 0:
        raise conflict("coproduction_share_required", "fix the partner share first")
    if target == "closed" and agreement.guarantee_outstanding_cents:
        settled = query_dicts(
            conn,
            """
            SELECT COUNT(*) AS settlement_rows
            FROM coproduction_settlements
            WHERE agreement_id = ? AND status = 'recorded'
            """,
            (agreement.id,),
        )
        if not int(settled[0]["settlement_rows"]):
            raise conflict("coproduction_guarantee_open", "settle before closing the agreement")


set_agreement_status = status_setter(
    "coproduction_agreements",
    "coproduction_agreement",
    get_agreement,
    AGREEMENT_STATUSES,
    AGREEMENT_TRANSITIONS,
    guard=_agreement_guard,
)


SETTLEMENT_STATUSES = ("recorded", "reversed")
SETTLEMENT_TRANSITIONS = {
    "recorded": ("reversed",),
    "reversed": (),
}


@dataclass(frozen=True)
class CoproductionSettlement(TimestampedRecord):
    agreement_id: int
    settled_on: str
    gross_cents: int
    partner_share_cents: int
    status: str
    notes: str

    @property
    def counted(self) -> bool:
        return self.status == "recorded"


_SETTLEMENTS = Family("coproduction_settlements", CoproductionSettlement, "coproduction_settlement")
_SETTLEMENT_SPECS: dict[str, FieldSpec] = {
    "gross_cents": ("money_cents", (0, 10_000_000_000, False)),
    "notes": ("optional_text", 500),
}
get_settlement = _SETTLEMENTS.get
update_settlement = _SETTLEMENTS.updater(_SETTLEMENT_SPECS)
list_settlements = _SETTLEMENTS.child_lister(
    get_agreement, "agreement_id", "settled_on", SETTLEMENT_STATUSES
)


def record_settlement(
    conn: Conn,
    agreement_id: int,
    *,
    actor: str,
    now: Stamp = None,
    **values: Any,
) -> CoproductionSettlement:
    """Record a settlement, computing the partner share from gross."""
    settled_on = values.pop("settled_on", None)
    settlement_values = clean_fields(values, _SETTLEMENT_SPECS, partial=False)
    require_present(settlement_values, "coproduction_settlement", "gross_cents")
    if not isinstance(settled_on, str) or not settled_on:
        raise conflict("settlement_date_required", "a settlement needs its date")
    gross = int(settlement_values["gross_cents"] or 0)
    with mutation(conn, actor, now) as (_actor, stamp):
        agreement = get_agreement(conn, agreement_id)
        if agreement.status not in ("signed", "settling"):
            raise conflict("coproduction_not_signed", "settlements follow signing")
        partner_share = gross * agreement.share_bp // 10000
        settlement_row = {
            **settlement_values,
            "agreement_id": agreement_id,
            "settled_on": settled_on,
            "partner_share_cents": partner_share,
            "status": "recorded",
        }
        settlement = _SETTLEMENTS.create(conn, settlement_row, actor, now)
        update_row(
            conn,
            "coproduction_agreements",
            agreement_id,
            {
                "recouped_cents": agreement.recouped_cents + partner_share,
                "status": "settling",
                "updated_at": stamp,
            },
        )
        audit_event(
            conn,
            _actor,
            stamp,
            "coproduction_settlement.recorded",
            "coproduction_settlement",
            settlement.id,
            "",
        )
    return get_settlement(conn, settlement.id)


def reverse_settlement(
    conn: Conn, settlement_id: int, *, actor: str, now: Stamp = None
) -> CoproductionSettlement:
    """Reverse a settlement, unwinding the recouped total."""
    with mutation(conn, actor, now) as (_actor, stamp):
        settlement = get_settlement(conn, settlement_id)
        if settlement.status != "recorded":
            raise conflict("settlement_not_counted", "only a counted settlement reverses")
        agreement = get_agreement(conn, settlement.agreement_id)
        update_row(
            conn,
            "coproduction_settlements",
            settlement_id,
            {"status": "reversed", "updated_at": stamp},
        )
        update_row(
            conn,
            "coproduction_agreements",
            agreement.id,
            {
                "recouped_cents": agreement.recouped_cents - settlement.partner_share_cents,
                "updated_at": stamp,
            },
        )
        audit_event(
            conn,
            _actor,
            stamp,
            "coproduction_settlement.reversed",
            "coproduction_settlement",
            settlement_id,
            "",
        )
    return get_settlement(conn, settlement_id)


def _settlement_guard(
    conn: Conn, settlement: CoproductionSettlement, target: str, extra: dict[str, Any]
) -> None:
    if target == "reversed":
        raise conflict("settlement_reverse_via_reverse", "reverse through reverse so totals move")


set_settlement_status = status_setter(
    "coproduction_settlements",
    "coproduction_settlement",
    get_settlement,
    SETTLEMENT_STATUSES,
    SETTLEMENT_TRANSITIONS,
    guard=_settlement_guard,
)


def agreements_by_partner(conn: Conn) -> list[dict[str, Any]]:
    """Co-production guarantee and recoupment by partner."""
    return query_dicts(
        conn,
        """
        SELECT partner, COUNT(*) AS agreements,
               SUM(guarantee_cents) AS guarantee_cents,
               SUM(recouped_cents) AS recouped_cents,
               SUM(MAX(guarantee_cents - recouped_cents, 0))
                   AS guarantee_outstanding_cents
        FROM coproduction_agreements
        WHERE status != 'closed'
        GROUP BY partner
        ORDER BY guarantee_outstanding_cents DESC, partner
        """,
    )


def settlements_by_year(conn: Conn) -> list[dict[str, Any]]:
    """Counted settlements and partner share by year."""
    return query_dicts(
        conn,
        """
        SELECT substr(settled_on, 1, 4) AS settlement_year,
               COUNT(*) AS settlements,
               SUM(gross_cents) AS gross_cents,
               SUM(partner_share_cents) AS partner_share_cents
        FROM coproduction_settlements
        WHERE status = 'recorded'
        GROUP BY settlement_year
        ORDER BY settlement_year
        """,
    )
