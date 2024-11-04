"""Gift vouchers and redemptions.

A voucher carries a face value and a live balance in
cents. Redemptions draw the balance down in the same
transaction that records them; redeeming past the balance
or after expiry is refused, never clamped.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from promptbook.errors import conflict
from promptbook.family import Family, TimestampedRecord
from promptbook.performances import get_performance
from promptbook.store import Conn, Stamp, mutation, query_dicts, update_row
from promptbook.timeutil import as_of_day, parse_date
from promptbook.transitions import status_setter
from promptbook.validation import FieldSpec, clean_fields, require_present

VOUCHER_STATUSES = ("active", "part_used", "redeemed", "expired", "cancelled")
VOUCHER_TRANSITIONS = {
    "active": ("part_used", "redeemed", "expired", "cancelled"),
    "part_used": ("redeemed", "expired", "cancelled"),
    "redeemed": (),
    "expired": (),
    "cancelled": (),
}
_VOUCHER_MONEY = ("money_cents", (0, 100_000_000, False))


@dataclass(frozen=True)
class GiftVoucher(TimestampedRecord):
    code: str
    face_cents: int
    balance_cents: int
    purchaser: str
    issued_on: str
    expires_on: str | None
    status: str
    notes: str

    @property
    def spent_cents(self) -> int:
        return self.face_cents - self.balance_cents


_VOUCHERS = Family("gift_vouchers", GiftVoucher, "gift_voucher")
_VOUCHER_SPECS: dict[str, FieldSpec] = {
    "code": ("code", 32),
    "face_cents": _VOUCHER_MONEY,
    "purchaser": ("optional_text", 160),
    "notes": ("optional_text", 500),
}
get_voucher = _VOUCHERS.get
update_voucher = _VOUCHERS.updater(
    {"purchaser": ("optional_text", 160), "notes": ("optional_text", 500)},
    unique_field="code",
)
list_vouchers = _VOUCHERS.lister("code", {"status": VOUCHER_STATUSES}, active=False)


def issue_voucher(
    conn: Conn,
    *,
    actor: str,
    issued_on: str,
    expires_on: str | None = None,
    now: Stamp = None,
    **values: Any,
) -> GiftVoucher:
    """Issue a voucher at full face value."""
    cleaned = clean_fields(values, _VOUCHER_SPECS, partial=False)
    require_present(cleaned, "gift_voucher", "code", "face_cents")
    face = int(cleaned["face_cents"] or 0)
    if face <= 0:
        raise conflict("voucher_face_required", "a voucher needs a positive face value")
    issued = parse_date("issued_on", issued_on)
    expiry = parse_date("expires_on", expires_on) if expires_on else None
    if expiry is not None and expiry < issued:
        raise conflict("voucher_expiry_invalid", "expiry cannot precede issue")
    row = {
        **cleaned,
        "balance_cents": face,
        "issued_on": issued.isoformat(),
        "expires_on": expiry.isoformat() if expiry else None,
        "status": "active",
    }
    return _VOUCHERS.create(conn, row, actor, now, unique_field="code")


set_voucher_status = status_setter(
    "gift_vouchers", "gift_voucher", get_voucher, VOUCHER_STATUSES, VOUCHER_TRANSITIONS
)


@dataclass(frozen=True)
class VoucherRedemption(TimestampedRecord):
    voucher_id: int
    performance_id: int | None
    redeemed_on: str
    amount_cents: int
    notes: str


_REDEMPTIONS = Family("voucher_redemptions", VoucherRedemption, "voucher_redemption")
_REDEMPTION_SPECS: dict[str, FieldSpec] = {
    "amount_cents": _VOUCHER_MONEY,
    "notes": ("optional_text", 500),
}
get_redemption = _REDEMPTIONS.get
list_redemptions = _REDEMPTIONS.child_lister(get_voucher, "voucher_id", "redeemed_on")


def redeem_voucher(
    conn: Conn,
    voucher_id: int,
    *,
    actor: str,
    redeemed_on: str,
    performance_id: int | None = None,
    now: Stamp = None,
    **values: Any,
) -> VoucherRedemption:
    """Draw down a voucher balance, refusing over-redemption."""
    cleaned = clean_fields(values, _REDEMPTION_SPECS, partial=False)
    amount = int(cleaned.get("amount_cents") or 0)
    if amount <= 0:
        raise conflict("voucher_amount_required", "a redemption needs an amount")
    day = parse_date("redeemed_on", redeemed_on)
    if performance_id is not None:
        get_performance(conn, performance_id)
    with mutation(conn, actor, now) as (_actor, stamp):
        voucher = get_voucher(conn, voucher_id)
        if voucher.status not in ("active", "part_used"):
            raise conflict("voucher_not_redeemable", "voucher cannot be redeemed")
        if voucher.expires_on and day.isoformat() > voucher.expires_on:
            raise conflict("voucher_expired", "voucher expired before this redemption")
        if amount > voucher.balance_cents:
            raise conflict("voucher_overredeemed", "redemption exceeds the balance")
        balance = voucher.balance_cents - amount
        status = "redeemed" if balance == 0 else "part_used"
        update_row(
            conn,
            "gift_vouchers",
            voucher_id,
            {"balance_cents": balance, "status": status, "updated_at": stamp},
        )
        row = {
            **cleaned,
            "voucher_id": voucher_id,
            "performance_id": performance_id,
            "redeemed_on": day.isoformat(),
            "amount_cents": amount,
        }
        return _REDEMPTIONS.create(conn, row, actor, now)


def voucher_liability(conn: Conn, *, as_of: str) -> dict[str, Any]:
    """Outstanding voucher balance the company still owes."""
    liability_day = as_of_day(as_of)
    totals = query_dicts(
        conn,
        """
        SELECT COUNT(*) AS vouchers,
               COALESCE(SUM(balance_cents), 0) AS liability_cents,
               COALESCE(SUM(face_cents), 0) AS face_cents,
               COALESCE(SUM(CASE WHEN expires_on IS NOT NULL
                                  AND expires_on < ?
                            THEN balance_cents ELSE 0 END), 0)
                   AS expired_balance_cents
        FROM gift_vouchers
        WHERE status IN ('active', 'part_used')
        """,
        (liability_day,),
    )[0]
    totals["as_of"] = liability_day
    totals["spent_cents"] = int(totals["face_cents"]) - int(totals["liability_cents"])
    return totals


def redemption_totals(conn: Conn, *, since: str, until: str) -> list[dict[str, Any]]:
    """Redemptions grouped by month in a window."""
    start = parse_date("since", since).isoformat()
    finish = parse_date("until", until).isoformat()
    if finish < start:
        raise conflict("window_inverted", "until must be on or after since")
    return query_dicts(
        conn,
        """
        SELECT substr(redeemed_on, 1, 7) AS month,
               COUNT(*) AS redemptions,
               SUM(amount_cents) AS amount_cents
        FROM voucher_redemptions
        WHERE redeemed_on BETWEEN ? AND ?
        GROUP BY month ORDER BY month
        """,
        (start, finish),
    )
