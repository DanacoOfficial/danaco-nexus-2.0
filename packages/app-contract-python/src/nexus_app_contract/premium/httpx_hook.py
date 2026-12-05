# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/app-contract-python/src/nexus_app_contract/premium/httpx_hook.py
# Responsibility:   Implements httpx_hook.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Wpięcie strażnika w klientów `httpx` (synchronicznego i asynchronicznego)."""

from nexus_app_contract.premium.guard import EgressGuard

_ORIGINALS: dict[str, object] = {}


def install_httpx_guard(guard: EgressGuard) -> None:
    import httpx

    uninstall_httpx_guard()
    original_send = httpx.Client.send
    original_async_send = httpx.AsyncClient.send

    def guarded_send(self, request, **kwargs):
        guard.check(str(request.url))
        return original_send(self, request, **kwargs)

    async def guarded_async_send(self, request, **kwargs):
        guard.check(str(request.url))
        return await original_async_send(self, request, **kwargs)

    _ORIGINALS["send"] = original_send
    _ORIGINALS["async_send"] = original_async_send
    httpx.Client.send = guarded_send
    httpx.AsyncClient.send = guarded_async_send


def uninstall_httpx_guard() -> None:
    if not _ORIGINALS:
        return
    import httpx

    httpx.Client.send = _ORIGINALS.pop("send")
    httpx.AsyncClient.send = _ORIGINALS.pop("async_send")

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
