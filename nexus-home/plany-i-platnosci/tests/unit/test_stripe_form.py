"""Kodowanie formularza w zapisie Stripe."""

from nexus_billing.stripe.form import encode_form


def test_nested_data_is_flattened_with_brackets() -> None:
    data = {
        "mode": "subscription",
        "line_items": [{"price": "price_1", "quantity": 1}],
        "subscription_data": {"metadata": {"nexus_sub": "u1"}},
        "expand": ["customer", "invoice"],
    }
    assert encode_form(data) == [
        ("mode", "subscription"),
        ("line_items[0][price]", "price_1"),
        ("line_items[0][quantity]", "1"),
        ("subscription_data[metadata][nexus_sub]", "u1"),
        ("expand[0]", "customer"),
        ("expand[1]", "invoice"),
    ]


def test_booleans_are_lowercase_and_none_is_skipped() -> None:
    assert encode_form({"active": True, "prorate": False, "email": None}) == [
        ("active", "true"),
        ("prorate", "false"),
    ]


def test_strings_are_not_treated_as_sequences() -> None:
    assert encode_form({"code": "ABC"}) == [("code", "ABC")]
