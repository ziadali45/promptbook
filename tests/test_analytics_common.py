"""Analytics guards: limits, thresholds, windows, shares."""

from __future__ import annotations

from conftest import raises_code
from promptbook.analytics_common import (
    as_of_date,
    require_limit,
    require_threshold_bp,
    share_bp,
    window,
    with_share,
    with_total_share,
)


def test_require_limit_bounds() -> None:
    assert require_limit(1) == 1
    assert require_limit(500) == 500
    with raises_code("limit_invalid"):
        require_limit(0)
    with raises_code("limit_invalid"):
        require_limit(501)
    with raises_code("limit_invalid"):
        require_limit(True)  # type: ignore[arg-type]


def test_require_threshold_bp_bounds() -> None:
    assert require_threshold_bp(0) == 0
    assert require_threshold_bp(10000) == 10000
    with raises_code("threshold_invalid"):
        require_threshold_bp(-1)
    with raises_code("threshold_invalid"):
        require_threshold_bp(10001)


def test_window_and_as_of_and_share() -> None:
    assert window("2027-03-01", "2027-03-31") == ("2027-03-01", "2027-03-31")
    with raises_code("window_inverted"):
        window("2027-03-31", "2027-03-01")
    assert as_of_date("2027-03-08") == "2027-03-08"
    with raises_code("as_of_invalid"):
        as_of_date("08/03/2027")
    assert share_bp(1, 4) == 2500
    assert share_bp(5, 0) == 0
    assert share_bp(0, 9) == 0


def test_with_share_attaches_bp_and_tolerates_none() -> None:
    records: list[dict[str, object]] = [
        {"sold": 3, "offered": 4},
        {"sold": None, "offered": None},
    ]
    enriched = with_share(records, "fill_bp", "sold", "offered")  # type: ignore[arg-type]
    assert enriched[0]["fill_bp"] == 7500
    assert enriched[1]["fill_bp"] == 0


def test_with_total_share_splits_the_column() -> None:
    buckets: list[dict[str, object]] = [{"seats": 30}, {"seats": 10}, {"seats": None}]
    enriched = with_total_share(buckets, "seat_bp", "seats")  # type: ignore[arg-type]
    assert [bucket["seat_bp"] for bucket in enriched] == [7500, 2500, 0]
    assert with_total_share([], "seat_bp", "seats") == []
