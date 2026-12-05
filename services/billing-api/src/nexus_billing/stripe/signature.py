# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/billing-api/src/nexus_billing/stripe/signature.py
# Responsibility:   Implements signature.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Weryfikacja podpisu webhooka Stripe (nagłówek `Stripe-Signature`).

Podpis to `HMAC-SHA256` z sekretu `whsec_…` nad zapisem `<znacznik czasu>.<surowa treść>`.
Na czas rotacji sekretu żądanie jest przyjmowane, gdy zgadza się z którymkolwiek sekretem z listy.
Bez ważnego podpisu treść nie jest rozbierana.
"""

from __future__ import annotations

import hashlib
import hmac
import json
import time
from collections.abc import Sequence
from typing import Any

TOLERANCE_S = 300


class SignatureError(Exception):
    """Nagłówek podpisu jest nieobecny, nieczytelny, przeterminowany albo niezgodny."""


def _parse_header(header: str) -> tuple[str, list[str]]:
    """Zwraca znacznik czasu i listę podpisów `v1` z nagłówka."""
    timestamp, signatures = "", []
    for part in header.split(","):
        key, _, value = part.strip().partition("=")
        if key == "t":
            timestamp = value
        elif key == "v1":
            signatures.append(value)
    return timestamp, signatures


def _digest(secret: str, timestamp: str, payload: bytes) -> str:
    return hmac.new(
        secret.encode("utf-8"), f"{timestamp}.".encode() + payload, hashlib.sha256
    ).hexdigest()


def verify_signature(
    payload: bytes,
    header: str,
    secrets: Sequence[str],
    tolerance_s: int = TOLERANCE_S,
    now: float | None = None,
) -> None:
    """Sprawdza podpis żądania; przy niezgodności z każdym sekretem zgłasza `SignatureError`."""
    candidates = [secret for secret in secrets if secret]
    if not candidates:
        raise SignatureError("Webhook nie jest skonfigurowany: brak sekretu podpisu.")
    if not header:
        raise SignatureError("Żądanie bez nagłówka Stripe-Signature.")
    timestamp, signatures = _parse_header(header)
    if not timestamp.isdigit() or not signatures:
        raise SignatureError("Nagłówek Stripe-Signature jest nieczytelny.")
    moment = time.time() if now is None else now
    if tolerance_s and abs(moment - int(timestamp)) > tolerance_s:
        raise SignatureError("Znacznik czasu podpisu jest poza dopuszczalnym oknem.")
    expected = [_digest(secret, timestamp, payload) for secret in candidates]
    if not any(hmac.compare_digest(want, got) for want in expected for got in signatures):
        raise SignatureError("Podpis żądania nie zgadza się z żadnym sekretem webhooka.")


def parse_event(
    payload: bytes,
    header: str,
    secrets: Sequence[str],
    tolerance_s: int = TOLERANCE_S,
    now: float | None = None,
) -> dict[str, Any]:
    """Weryfikuje podpis i zwraca zdarzenie Stripe jako słownik."""
    verify_signature(payload, header, secrets, tolerance_s, now)
    try:
        event = json.loads(payload.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as error:
        raise SignatureError("Treść zdarzenia nie jest poprawnym JSON-em.") from error
    if not isinstance(event, dict) or not isinstance(event.get("id"), str):
        raise SignatureError("Zdarzenie bez identyfikatora.")
    return event


def sign_payload(payload: bytes, secret: str, timestamp: int | None = None) -> str:
    """Buduje nagłówek `Stripe-Signature` do testów i prób lokalnych."""
    moment = int(time.time()) if timestamp is None else timestamp
    return f"t={moment},v1={_digest(secret, str(moment), payload)}"

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
