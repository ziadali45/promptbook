"""Commissioned writing and its payment instalments.

A commission carries a total fee; instalments schedule
that fee in stages (signing, first draft, delivery) and
can never schedule or pay past the fee itself.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from promptbook.errors import conflict
from promptbook.family import Family, TimestampedRecord
from promptbook.productions import get_production
from promptbook.store import Conn, Stamp, audit_event, mutation, query_dicts, update_row
from promptbook.timeutil import parse_date
from promptbook.transitions import status_setter
from promptbook.validation import FieldSpec, clean_fields, require_present

COMMISSION_STATUSES = (
    "briefed",
    "drafting",
    "delivered",
    "accepted",
    "produced",
    "abandoned",
)
COMMISSION_TRANSITIONS = {
    "briefed": ("drafting", "abandoned"),
    "drafting": ("delivered", "abandoned"),
    "delivered": ("accepted", "drafting"),
    "accepted": ("produced",),
    "produced": (),
    "abandoned": ("briefed",),
}

_FEE = ("money_cents", (0, 10_000_000_000, False))


@dataclass(frozen=True)
class Commission(TimestampedRecord):
    code: str
    title: str
    writer: str
    production_id: int | None
    fee_cents: int
    paid_cents: int
    commissioned_on: str | None
    delivery_due_on: str | None
    status: str
    notes: str

    @property
    def unpaid_cents(self) -> int:
        return self.fee_cents - self.paid_cents


_COMMISSIONS = Family("commissions", Commission, "commission")
_COMMISSION_SPECS: dict[str, FieldSpec] = {
    "code": ("code", 32),
    "title": ("text", 200),
    "writer": ("text", 160),
    "fee_cents": _FEE,
    "notes": ("optional_text", 500),
}
get_commission = _COMMISSIONS.get
update_commission = _COMMISSIONS.updater(_COMMISSION_SPECS, unique_field="code")
list_commissions = _COMMISSIONS.lister(
    "code", {"status": COMMISSION_STATUSES}, active=False
)


def create_commission(
    conn: Conn,
    *,
    actor: str,
    production_id: int | None = None,
    commissioned_on: str | None = None,
    delivery_due_on: str | None = None,
    now: Stamp = None,
    **values: Any,
) -> Commission:
    """Brief a writer, checking the delivery window."""
    cleaned = clean_fields(values, _COMMISSION_SPECS, partial=False)
    require_present(cleaned, "commission", "code", "title", "writer")
    if production_id is not None:
        get_production(conn, production_id)
    briefed = parse_date("commissioned_on", commissioned_on) if commissioned_on else None
    due = parse_date("delivery_due_on", delivery_due_on) if delivery_due_on else None
    if briefed is not None and due is not None and due < briefed:
        raise conflict(
            "commission_window_invalid",
            "delivery cannot be due before the commission is briefed",
        )
    row = {
        **cleaned,
        "production_id": production_id,
        "fee_cents": cleaned.get("fee_cents") or 0,
        "paid_cents": 0,
        "commissioned_on": briefed.isoformat() if briefed else None,
        "delivery_due_on": due.isoformat() if due else None,
        "status": "briefed",
    }
    return _COMMISSIONS.create(conn, row, actor, now, unique_field="code")


set_commission_status = status_setter(
    "commissions",
    "commission",
    get_commission,
    COMMISSION_STATUSES,
    COMMISSION_TRANSITIONS,
)

INSTALMENT_STATUSES = ("scheduled", "due", "paid", "waived")
INSTALMENT_TRANSITIONS = {
    "scheduled": ("due", "paid", "waived"),
    "due": ("paid", "waived"),
    "paid": (),
    "waived": ("scheduled",),
}


@dataclass(frozen=True)
class CommissionInstalment(TimestampedRecord):
    commission_id: int
    label: str
    due_on: str | None
    amount_cents: int
    paid_on: str | None
    status: str
    notes: str


_INSTALMENTS = Family(
    "commission_instalments", CommissionInstalment, "commission_instalment"
)
_INSTALMENT_SPECS: dict[str, FieldSpec] = {
    "label": ("text", 160),
    "amount_cents": _FEE,
    "notes": ("optional_text", 500),
}
get_instalment = _INSTALMENTS.get
update_instalment = _INSTALMENTS.updater(_INSTALMENT_SPECS)
list_instalments = _INSTALMENTS.child_lister(
    get_commission, "commission_id", "due_on", INSTALMENT_STATUSES
)


def _scheduled_cents(conn: Conn, commission_id: int) -> int:
    rows = query_dicts(
        conn,
        """
        SELECT COALESCE(SUM(amount_cents), 0) AS scheduled
        FROM commission_instalments
        WHERE commission_id = ? AND status != 'waived'
        """,
        (commission_id,),
    )
    return int(rows[0]["scheduled"])


def schedule_instalment(
    conn: Conn,
    commission_id: int,
    *,
    actor: str,
    due_on: str | None = None,
    now: Stamp = None,
    **values: Any,
) -> CommissionInstalment:
    """Schedule a fee stage, refusing to overschedule."""
    cleaned = clean_fields(values, _INSTALMENT_SPECS, partial=False)
    require_present(cleaned, "commission_instalment", "label")
    amount = cleaned.get("amount_cents") or 0
    with mutation(conn, actor, now):
        commission = get_commission(conn, commission_id)
        if commission.status == "abandoned":
            raise conflict(
                "commission_abandoned", "an abandoned commission schedules nothing"
            )
        if commission.fee_cents and _scheduled_cents(conn, commission_id) + amount > (
            commission.fee_cents
        ):
            raise conflict(
                "commission_overscheduled",
                "instalments would schedule past the commission fee",
            )
        row = {
            **cleaned,
            "commission_id": commission_id,
            "amount_cents": amount,
            "due_on": parse_date("due_on", due_on).isoformat() if due_on else None,
            "paid_on": None,
            "status": "scheduled",
        }
        return _INSTALMENTS.create(conn, row, actor, now)


def pay_instalment(
    conn: Conn,
    instalment_id: int,
    *,
    actor: str,
    paid_on: str,
    now: Stamp = None,
) -> CommissionInstalment:
    """Pay a due instalment and draw down the fee balance."""
    paid_day = parse_date("paid_on", paid_on).isoformat()
    with mutation(conn, actor, now) as (_actor, stamp):
        stage = get_instalment(conn, instalment_id)
        if stage.status not in ("scheduled", "due"):
            raise conflict(
                "instalment_not_payable",
                f"a {stage.status} instalment cannot be paid",
            )
        commission = get_commission(conn, stage.commission_id)
        if commission.fee_cents and stage.amount_cents > commission.unpaid_cents:
            raise conflict(
                "commission_overpaid",
                "paying this stage would pass the commission fee",
            )
        update_row(
            conn,
            "commission_instalments",
            instalment_id,
            {"status": "paid", "paid_on": paid_day, "updated_at": stamp},
        )
        update_row(
            conn,
            "commissions",
            commission.id,
            {
                "paid_cents": commission.paid_cents + stage.amount_cents,
                "updated_at": stamp,
            },
        )
        audit_event(
            conn,
            _actor,
            stamp,
            "commission_instalment.paid",
            "commission_instalment",
            instalment_id,
            paid_day,
        )
    return get_instalment(conn, instalment_id)


def _instalment_guard(
    conn: Conn, stage: CommissionInstalment, target: str, extra: dict[str, Any]
) -> None:
    if target == "paid":
        raise conflict(
            "instalment_pay_via_pay",
            "pay an instalment through pay so the fee balance moves",
        )
    if target == "scheduled":
        extra["paid_on"] = None


set_instalment_status = status_setter(
    "commission_instalments",
    "commission_instalment",
    get_instalment,
    INSTALMENT_STATUSES,
    INSTALMENT_TRANSITIONS,
    guard=_instalment_guard,
)


def commission_pipeline(conn: Conn) -> list[dict[str, Any]]:
    """Commissions, fees, and unpaid balance per status."""
    return query_dicts(
        conn,
        """
        SELECT status, COUNT(*) AS commissions,
               SUM(fee_cents) AS fee_cents,
               SUM(paid_cents) AS paid_cents,
               SUM(fee_cents - paid_cents) AS unpaid_cents
        FROM commissions
        GROUP BY status
        ORDER BY unpaid_cents DESC, status
        """,
    )


def instalments_due(conn: Conn, *, as_of: str) -> list[dict[str, Any]]:
    """Unpaid instalments due on or before a date."""
    day = parse_date("as_of", as_of).isoformat()
    return query_dicts(
        conn,
        """
        SELECT i.id AS instalment_id, c.code AS commission_code,
               c.writer, i.label, i.due_on, i.amount_cents,
               CAST(julianday(?) - julianday(i.due_on) AS INTEGER)
                   AS days_overdue
        FROM commission_instalments i
        JOIN commissions c ON c.id = i.commission_id
        WHERE i.status IN ('scheduled', 'due')
          AND i.due_on IS NOT NULL AND i.due_on <= ?
        ORDER BY i.due_on, c.code, i.id
        """,
        (day, day),
    )


def delivery_risk(conn: Conn, *, as_of: str) -> list[dict[str, Any]]:
    """Undelivered commissions due within thirty days."""
    day = parse_date("as_of", as_of).isoformat()
    return query_dicts(
        conn,
        """
        SELECT c.id AS commission_id, c.code, c.title, c.writer,
               c.delivery_due_on, c.status,
               c.fee_cents - c.paid_cents AS unpaid_cents,
               CAST(julianday(c.delivery_due_on) - julianday(?)
                    AS INTEGER) AS days_left
        FROM commissions c
        WHERE c.status IN ('briefed', 'drafting')
          AND c.delivery_due_on IS NOT NULL
          AND c.delivery_due_on <= date(?, '+30 days')
        ORDER BY c.delivery_due_on, c.code
        """,
        (day, day),
    )
