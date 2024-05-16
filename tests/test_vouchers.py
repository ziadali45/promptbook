"""Gift vouchers and redemptions."""

from __future__ import annotations

import sqlite3

from conftest import act, raises_code
from promptbook.vouchers import issue_voucher, list_vouchers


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
