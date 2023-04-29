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


def test_choice_int_and_flag_cleaning() -> None:
    kinds = ("choice", ("actor", "crew"))
    assert clean_value("kind", "actor", kinds) == "actor"
    assert clean_value("kind", None, kinds) is None
    with raises_code("kind_invalid"):
        clean_value("kind", "star", kinds)
    seats = ("int", (1, 500, True))
    assert clean_value("seats", 120, seats) == 120
    with raises_code("seats_invalid"):
        clean_value("seats", True, seats)
    with raises_code("seats_invalid"):
        clean_value("seats", "120", seats)
    with raises_code("seats_required"):
        clean_value("seats", None, seats)
    with raises_code("seats_out_of_range"):
        clean_value("seats", 0, seats)
    with raises_code("seats_out_of_range"):
        clean_value("seats", 501, seats)
    assert clean_value("seats", None, ("int", (1, 500, False))) is None
    assert clean_value("active", True, ("flag", None)) == 1
    assert clean_value("active", 0, ("flag", None)) == 0
    assert clean_value("active", None, ("flag", None)) is None
    with raises_code("active_invalid"):
        clean_value("active", "yes", ("flag", None))
    with raises_code("field_spec_invalid"):
        clean_value("odd", 1, ("mystery", None))


def test_clean_fields_materialisation_and_unknown() -> None:
    specs = {
        "code": ("code", 32),
        "notes": ("optional_text", 100),
        "kind": ("choice", ("actor",)),
        "seats": ("int", (1, 9, False)),
        "price": OPTIONAL_MONEY,
    }
    cleaned = clean_fields({"code": "A-1"}, specs, partial=False)
    assert cleaned == {
        "code": "A-1",
        "notes": "",
        "kind": None,
        "seats": None,
        "price": None,
    }
    assert clean_fields({"code": "A-1"}, specs, partial=True) == {"code": "A-1"}
    with raises_code("unknown_field"):
        clean_fields({"surprise": 1}, specs, partial=True)
    with raises_code("venue_name_required"):
        require_present({"name": ""}, "venue", "name")
    require_present({"name": "Grand"}, "venue", "name")
