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
from promptbook.store import Conn, Stamp
from promptbook.timeutil import parse_date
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
