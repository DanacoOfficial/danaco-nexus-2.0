# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/agent-domain/src/nexus_agent/research/web_safety.py
# Responsibility:   Implements web_safety.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl

"""Bezpieczne pobieranie stron: kontrola adresów, rozwiązywanie nazw i klient HTTP
odporny na SSRF."""

from __future__ import annotations

import ipaddress
import re
import socket
from collections.abc import Callable, Iterable
from typing import Any
from urllib.parse import urlsplit

import httpcore
import httpx

BLOCKED_SUFFIXES = (".localhost", ".local", ".internal", ".lan", ".home.arpa", ".intranet")

USER_AGENT = "Mozilla/5.0 (compatible; DanacoNexus/0.1; +https://danaco-nexus.pl)"

ACCEPT = "text/html,application/xhtml+xml,application/pdf;q=0.9,text/plain;q=0.8,*/*;q=0.5"


MAX_REDIRECTS = 5


Resolver = Callable[[str, int], list[str]]


class FetchError(Exception):
    """Nie udało się pobrać strony (komunikat dla użytkownika / modelu)."""


class BlockedAddressError(FetchError):
    """Wyjątek oznacza adres niedozwolony: inny protokół, adres prywatny, lokalny albo
    zarezerwowany."""


def system_resolve(host: str, port: int) -> list[str]:
    """Funkcja zwraca adresy IP nazwy hosta (systemowy resolver)."""
    try:
        infos = socket.getaddrinfo(host, port, type=socket.SOCK_STREAM)
    except socket.gaierror as error:
        raise FetchError(f"Nie można odnaleźć serwera {host}.") from error
    return list(dict.fromkeys(str(info[4][0]) for info in infos))


def is_public_ip(value: str) -> bool:
    """Czy adres IP jest publiczny (nie prywatny, lokalny, zarezerwowany ani grupowy)."""
    try:
        address = ipaddress.ip_address(value.split("%", 1)[0])
    except ValueError:
        return False
    if isinstance(address, ipaddress.IPv6Address):
        mapped = address.ipv4_mapped or address.sixtofour
        if mapped is not None:
            address = mapped
        elif address in ipaddress.ip_network("64:ff9b::/96"):
            address = ipaddress.IPv4Address(int(address) & 0xFFFFFFFF)
    return address.is_global and not address.is_multicast


def _public_addresses(host: str, port: int, resolve: Resolver) -> list[str]:
    host = host.strip("[]").rstrip(".").lower()
    if not host or host == "localhost" or host.endswith(BLOCKED_SUFFIXES):
        raise BlockedAddressError(f"Adres {host or '(pusty)'} jest niedozwolony (sieć lokalna).")
    try:
        ipaddress.ip_address(host)
        addresses = [host]
    except ValueError:
        # Zapisy liczbowe w rodzaju „2130706433” czy „0x7f.1” system zamienia na adresy IP.
        if re.fullmatch(r"(0x[0-9a-f]*|\d+)(\.(0x[0-9a-f]*|\d+))*", host):
            raise BlockedAddressError(f"Adres {host} jest niedozwolony.") from None
        addresses = resolve(host, port)
    if not addresses:
        raise FetchError(f"Nie można odnaleźć serwera {host}.")
    blocked = [address for address in addresses if not is_public_ip(address)]
    if blocked:
        raise BlockedAddressError(
            f"Adres {host} wskazuje sieć prywatną lub lokalną ({blocked[0]}) – pobieranie "
            f"zablokowane."
        )
    return addresses


def check_url(url: str, resolve: Resolver = system_resolve) -> str:
    """Sprawdza adres (protokół, host, publiczny adres IP); zwraca adres znormalizowany."""
    url = url.strip()
    try:
        parts = urlsplit(url)
        port = parts.port
    except ValueError as error:
        raise BlockedAddressError(f"Nieprawidłowy adres: {url[:200]}") from error
    if parts.scheme.lower() not in {"http", "https"}:
        raise BlockedAddressError("Dozwolone są tylko adresy http:// i https://.")
    if parts.username or parts.password:
        raise BlockedAddressError("Adresy z danymi logowania są niedozwolone.")
    if not parts.hostname:
        raise BlockedAddressError("Adres nie zawiera nazwy serwera.")
    _public_addresses(
        parts.hostname, port or (443 if parts.scheme.lower() == "https" else 80), resolve
    )
    return url


class _SafeBackend(httpcore.SyncBackend):
    """Klasa nawiązuje połączenia TCP wyłącznie na sprawdzone, publiczne adresy IP."""

    def __init__(self, resolve: Resolver) -> None:
        self._resolve = resolve

    def connect_tcp(
        self,
        host: str,
        port: int,
        timeout: float | None = None,
        local_address: str | None = None,
        socket_options: Iterable[Any] | None = None,
    ) -> httpcore.NetworkStream:
        addresses = _public_addresses(host, port, self._resolve)
        last_error: Exception | None = None
        for address in addresses:
            try:
                return super().connect_tcp(address, port, timeout, local_address, socket_options)
            except httpcore.ConnectError as error:
                last_error = error
        raise httpcore.ConnectError(str(last_error or f"Brak połączenia z {host}"))


class _SafeTransport(httpx.HTTPTransport):
    def __init__(self, resolve: Resolver) -> None:
        super().__init__(retries=1)
        self._pool = httpcore.ConnectionPool(
            ssl_context=httpx.create_ssl_context(),
            max_connections=20,
            network_backend=_SafeBackend(resolve),
        )


def safe_client(timeout: float = 30, resolve: Resolver = system_resolve) -> httpx.Client:
    """Funkcja tworzy klienta HTTP z blokadą adresów prywatnych na poziomie połączenia (bez proxy z
    otoczenia)."""
    return httpx.Client(
        transport=_SafeTransport(resolve),
        timeout=httpx.Timeout(timeout, connect=min(timeout, 15)),
        follow_redirects=False,
        trust_env=False,
        headers={"User-Agent": USER_AGENT, "Accept": ACCEPT, "Accept-Language": "pl,en;q=0.8"},
    )

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
