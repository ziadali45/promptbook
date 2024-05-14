"""Gift vouchers and redemptions.

A voucher carries a face value and a live balance in
cents. Redemptions draw the balance down in the same
transaction that records them; redeeming past the balance
or after expiry is refused, never clamped.
"""

from __future__ import annotations

from dataclasses import dataclass

from promptbook.family import Family, TimestampedRecord
from promptbook.validation import FieldSpec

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
