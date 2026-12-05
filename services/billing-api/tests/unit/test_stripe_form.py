# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/billing-api/tests/unit/test_stripe_form.py
# Responsibility:   Implements test_stripe_form.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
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

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
