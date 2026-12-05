# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/billing-api/tests/unit/test_signature.py
# Responsibility:   Implements test_signature.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Podpis webhooka Stripe: lista sekretów (bieżący i poprzedni), okno czasu, nieczytelny nagłówek."""

import json

import pytest

from nexus_billing.stripe.signature import (
    SignatureError,
    parse_event,
    sign_payload,
    verify_signature,
)

NEW = "whsec_" + "n" * 24
OLD = "whsec_" + "o" * 24
OTHER = "whsec_" + "x" * 24
NOW = 1_800_000_000
PAYLOAD = json.dumps({"id": "evt_1", "type": "invoice.paid"}).encode()


def test_signature_with_current_secret_is_accepted() -> None:
    header = sign_payload(PAYLOAD, NEW, NOW)
    verify_signature(PAYLOAD, header, [NEW, OLD], now=NOW)


def test_signature_with_previous_secret_is_accepted() -> None:
    header = sign_payload(PAYLOAD, OLD, NOW)
    verify_signature(PAYLOAD, header, [NEW, OLD], now=NOW)


def test_signature_with_unknown_secret_is_rejected() -> None:
    header = sign_payload(PAYLOAD, OTHER, NOW)
    with pytest.raises(SignatureError, match="żadnym sekretem"):
        verify_signature(PAYLOAD, header, [NEW, OLD], now=NOW)


def test_changed_payload_is_rejected() -> None:
    header = sign_payload(PAYLOAD, NEW, NOW)
    with pytest.raises(SignatureError):
        verify_signature(PAYLOAD + b" ", header, [NEW], now=NOW)


@pytest.mark.parametrize("shift", [301, -301])
def test_timestamp_outside_window_is_rejected(shift: int) -> None:
    header = sign_payload(PAYLOAD, NEW, NOW)
    with pytest.raises(SignatureError, match="poza dopuszczalnym oknem"):
        verify_signature(PAYLOAD, header, [NEW], now=NOW + shift)


def test_timestamp_at_window_edge_is_accepted() -> None:
    header = sign_payload(PAYLOAD, NEW, NOW)
    verify_signature(PAYLOAD, header, [NEW], now=NOW + 300)


@pytest.mark.parametrize("header", ["", "v1=abc", "t=abc,v1=abc", "t=123", "śmieci"])
def test_malformed_header_is_rejected(header: str) -> None:
    with pytest.raises(SignatureError):
        verify_signature(PAYLOAD, header, [NEW], now=NOW)


def test_empty_secret_list_is_rejected() -> None:
    with pytest.raises(SignatureError, match="brak sekretu"):
        verify_signature(PAYLOAD, sign_payload(PAYLOAD, NEW, NOW), ["", ""], now=NOW)


def test_header_with_two_signatures_matches_any() -> None:
    good = sign_payload(PAYLOAD, NEW, NOW)
    header = f"{good},v1={'0' * 64}"
    verify_signature(PAYLOAD, header, [NEW], now=NOW)


def test_parse_event_returns_event_after_verification() -> None:
    header = sign_payload(PAYLOAD, OLD, NOW)
    assert parse_event(PAYLOAD, header, [NEW, OLD], now=NOW)["type"] == "invoice.paid"


@pytest.mark.parametrize("body", [b"nie json", b"[1]", b'{"type": "x"}', b"\xff\xfe"])
def test_parse_event_rejects_invalid_body_even_with_valid_signature(body: bytes) -> None:
    header = sign_payload(body, NEW, NOW)
    with pytest.raises(SignatureError):
        parse_event(body, header, [NEW], now=NOW)

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
