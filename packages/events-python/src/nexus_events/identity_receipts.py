# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/events-python/src/nexus_events/identity_receipts.py
# Responsibility:   Implements identity_receipts.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Klient HTTP tras wewnętrznych `nexus-identity` dla potwierdzeń usunięcia i części eksportu."""

from collections.abc import Awaitable, Callable, Mapping

import httpx
from nexus_api_contracts.http_transport import require_safe_url

TokenProvider = Callable[[], Awaitable[str]]
INTERNAL_PREFIX = "/api/identity/v1/internal"
TIMEOUT_SECONDS = 10.0


class ReceiptRejectedError(RuntimeError):
    """`nexus-identity` odrzucił potwierdzenie albo część eksportu."""


class HttpIdentityReceipts:
    def __init__(
        self, base_url: str, token: TokenProvider, client: httpx.AsyncClient | None = None
    ):
        require_safe_url(base_url)
        self._base_url = base_url.rstrip("/")
        self._token = token
        self._client = client or httpx.AsyncClient(timeout=TIMEOUT_SECONDS)

    async def close(self) -> None:
        await self._client.aclose()

    async def _headers(self, extra: Mapping[str, str]) -> dict[str, str]:
        return {"Authorization": f"Bearer {await self._token()}", **extra}

    async def send_deletion_receipt(
        self, subject: str, component: str, deletion_id: str, result: str, counts: Mapping[str, int]
    ) -> None:
        response = await self._client.post(
            f"{self._base_url}{INTERNAL_PREFIX}/deletions/{subject}/receipts/{component}",
            json={"deletion_id": deletion_id, "result": result, "counts": dict(counts)},
            headers=await self._headers({"Idempotency-Key": deletion_id}),
        )
        if response.status_code not in (200, 201, 204):
            raise ReceiptRejectedError(f"potwierdzenie usunięcia: HTTP {response.status_code}")

    async def send_export_part(
        self, export_id: str, component: str, archive: bytes, digest: str
    ) -> None:
        response = await self._client.put(
            f"{self._base_url}{INTERNAL_PREFIX}/exports/{export_id}/parts/{component}",
            content=archive,
            headers=await self._headers({"Content-Type": "application/zip", "Repr-Digest": digest}),
        )
        if response.status_code not in (200, 201):
            raise ReceiptRejectedError(f"część eksportu: HTTP {response.status_code}")

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
