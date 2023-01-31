"""Validation refusals: nothing clamped, defaulted, or skipped."""

from __future__ import annotations

from conftest import raises_code
from promptbook.validation import clean_fields, clean_value, require_present

MONEY = ("money_cents", (0, 1_000_000, True))
OPTIONAL_MONEY = ("money_cents", (0, 1_000_000, False))


def test_money_cents_exact_parsing() -> None:
    assert clean_value("price", 1250, MONEY) == 1250
    assert clean_value("price", "12.50", MONEY) == 1250
    assert clean_value("price", "0.01", MONEY) == 1
    assert clean_value("price", None, OPTIONAL_MONEY) is None
    with raises_code("price_fractional_cents"):
        clean_value("price", "12.505", MONEY)
    with raises_code("price_invalid"):
        clean_value("price", "twelve", MONEY)
    with raises_code("price_invalid"):
        clean_value("price", True, MONEY)
    with raises_code("price_invalid"):
        clean_value("price", 12.5, MONEY)
    with raises_code("price_required"):
        clean_value("price", None, MONEY)
    with raises_code("price_out_of_range"):
        clean_value("price", -1, MONEY)
    with raises_code("price_out_of_range"):
        clean_value("price", "10000.01", MONEY)


def test_code_and_text_cleaning() -> None:
    assert clean_value("code", " prod-hamlet ", ("code", 32)) == "PROD-HAMLET"
    with raises_code("code_invalid"):
        clean_value("code", "has spaces", ("code", 32))
    with raises_code("code_invalid"):
        clean_value("code", "", ("code", 32))
    with raises_code("code_invalid"):
        clean_value("code", 42, ("code", 32))
    with raises_code("code_invalid"):
        clean_value("code", "X" * 33, ("code", 32))
    assert clean_value("title", " Hamlet ", ("text", 160)) == "Hamlet"
    with raises_code("title_required"):
        clean_value("title", "  ", ("text", 160))
    with raises_code("title_required"):
        clean_value("title", None, ("text", 160))
    with raises_code("title_invalid"):
        clean_value("title", 7, ("text", 160))
    with raises_code("title_too_long"):
        clean_value("title", "x" * 161, ("text", 160))
    assert clean_value("notes", None, ("optional_text", 10)) == ""
