# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/events-python/tests/test_bus_identity_receipts.py
# Responsibility:   Implements test_bus_identity_receipts.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
import json

import httpx
import pytest
from nexus_api_contracts.http_transport import InsecureUrlError
from nexus_events.identity_receipts import HttpIdentityReceipts, ReceiptRejectedError

BASE = "http://127.0.0.1:9211"
SUB, DELETION, EXPORT = "sub-1", "del-1", "exp-1"


async def _token() -> str:
    return "token-uslugi"


def _client(status: int, seen: list[httpx.Request]) -> HttpIdentityReceipts:
    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        return httpx.Response(status)

    transport = httpx.MockTransport(handler)
    return HttpIdentityReceipts(BASE, _token, httpx.AsyncClient(transport=transport))


async def test_potwierdzenie_usuniecia_idzie_trasa_wewnetrzna_z_kluczem_idempotencji() -> None:
    seen: list[httpx.Request] = []
    receipts = _client(200, seen)
    await receipts.send_deletion_receipt(SUB, "cloud", DELETION, "deleted", {"files": 2})
    (request,) = seen
    assert request.method == "POST"
    assert request.url.path == f"/api/identity/v1/internal/deletions/{SUB}/receipts/cloud"
    assert request.headers["Idempotency-Key"] == DELETION
    assert request.headers["Authorization"] == "Bearer token-uslugi"
    assert json.loads(request.content) == {
        "deletion_id": DELETION,
        "result": "deleted",
        "counts": {"files": 2},
    }
    await receipts.close()


async def test_czesc_eksportu_idzie_jako_zip_z_repr_digest() -> None:
    seen: list[httpx.Request] = []
    receipts = _client(201, seen)
    await receipts.send_export_part(EXPORT, "cloud", b"PK", "sha-256=:abc=:")
    (request,) = seen
    assert request.method == "PUT"
    assert request.url.path == f"/api/identity/v1/internal/exports/{EXPORT}/parts/cloud"
    assert request.headers["Content-Type"] == "application/zip"
    assert request.headers["Repr-Digest"] == "sha-256=:abc=:"
    assert request.content == b"PK"
    await receipts.close()


async def test_odrzucenie_przez_tozsamosc_jest_bledem() -> None:
    receipts = _client(409, [])
    with pytest.raises(ReceiptRejectedError, match="409"):
        await receipts.send_deletion_receipt(SUB, "cloud", DELETION, "deleted", {})
    with pytest.raises(ReceiptRejectedError, match="409"):
        await receipts.send_export_part(EXPORT, "cloud", b"PK", "sha-256=:abc=:")
    await receipts.close()


def test_adres_spoza_petli_zwrotnej_wymaga_https() -> None:
    with pytest.raises(InsecureUrlError):
        HttpIdentityReceipts("http://tozsamosc.example", _token)

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
