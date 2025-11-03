"""Gift vouchers and redemptions."""

from __future__ import annotations

import sqlite3

from conftest import act, raises_code
from promptbook.vouchers import (
    get_voucher,
    issue_voucher,
    list_redemptions,
    list_vouchers,
    redeem_voucher,
)


def test_issue_voucher_at_face_value(db: sqlite3.Connection) -> None:
    birthday = act(
        issue_voucher,
        db,
        code="GV-100",
        face_cents=5000,
        purchaser="Pat",
        issued_on="2027-01-15",
        expires_on="2028-01-15",
    )
    assert birthday.balance_cents == 5000
    assert birthday.spent_cents == 0
    assert birthday.status == "active"
    with raises_code("voucher_face_required"):
        act(issue_voucher, db, code="GV-0", face_cents=0, issued_on="2027-01-15")
    with raises_code("voucher_expiry_invalid"):
        act(
            issue_voucher,
            db,
            code="GV-OLD",
            face_cents=1000,
            issued_on="2027-06-01",
            expires_on="2027-01-01",
        )
    assert [v.code for v in list_vouchers(db).items] == ["GV-100"]


def test_redeem_draws_balance_down(db: sqlite3.Connection) -> None:
    gift = act(
        issue_voucher,
        db,
        code="GV-200",
        face_cents=8000,
        issued_on="2027-02-01",
        expires_on="2027-12-31",
    )
    spent = act(redeem_voucher, db, gift.id, redeemed_on="2027-03-01", amount_cents=3000)
    assert spent.amount_cents == 3000
    after = get_voucher(db, gift.id)
    assert after.balance_cents == 5000
    assert after.status == "part_used"
    with raises_code("voucher_overredeemed"):
        act(redeem_voucher, db, gift.id, redeemed_on="2027-03-02", amount_cents=6000)
    with raises_code("voucher_expired"):
        act(redeem_voucher, db, gift.id, redeemed_on="2028-01-02", amount_cents=1000)
    act(redeem_voucher, db, gift.id, redeemed_on="2027-04-01", amount_cents=5000)
    assert get_voucher(db, gift.id).status == "redeemed"
    assert len(list_redemptions(db, gift.id).items) == 2


def test_redemption_refusals(db: sqlite3.Connection) -> None:
    from conftest import refuses
    from promptbook.vouchers import redemption_totals, set_voucher_status

    card = act(
        issue_voucher,
        db,
        code="GV-300",
        face_cents=2000,
        issued_on="2027-01-10",
        expires_on="2027-12-31",
    )
    refuses(
        "voucher_amount_required",
        redeem_voucher,
        db,
        card.id,
        redeemed_on="2027-02-01",
        amount_cents=0,
    )
    act(set_voucher_status, db, card.id, status="cancelled")
    refuses(
        "voucher_not_redeemable",
        redeem_voucher,
        db,
        card.id,
        redeemed_on="2027-02-01",
        amount_cents=500,
    )
    with raises_code("window_inverted"):
        redemption_totals(db, since="2027-03-01", until="2027-02-01")
    assert redemption_totals(db, since="2027-01-01", until="2027-12-31") == []
