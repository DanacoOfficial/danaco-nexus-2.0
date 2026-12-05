# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/agent-domain/src/nexus_agent/sandbox/network_policy.py
# Responsibility:   Implements network_policy.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl

"""Reguły adresów i portów pośrednika sieci: co wolno otworzyć, a co jest adresem
własnym serwera."""

from __future__ import annotations

import contextlib
import functools
import ipaddress
import logging
import re
from pathlib import Path

from nexus_agent.config import get_settings

logger = logging.getLogger(__name__)


#: Stała zawiera adres przekaźnika w piaskownicy — wartość zmiennych ``HTTP(S)_PROXY``.
PORT = 3128
ADDRESS = f"http://127.0.0.1:{PORT}"


#: Stałe wskazują pliki jądra z adresami interfejsów hosta: IPv4 w drzewie tras, IPv6 w wykazie
#: adresów.
FIB_TRIE = Path("/proc/net/fib_trie")


IF_INET6 = Path("/proc/net/if_inet6")


def ports(text: str) -> frozenset[int]:
    """Porty z ustawienia (``"80,443"``); wpis, który nie jest numerem portu, odpada z
    ostrzeżeniem."""
    result: set[int] = set()
    for entry in re.split(r"[\s,;]+", text.strip()):
        if re.fullmatch(r"[0-9]{1,5}", entry) and 0 < int(entry) < 65536:
            result.add(int(entry))
        elif entry:
            logger.warning("Pośrednik sieci: „%s” nie jest numerem portu — pomijam", entry)
    return frozenset(result)


def network(text: str) -> tuple[ipaddress.IPv4Network | ipaddress.IPv6Network, ...]:
    """Funkcja zwraca adresy i sieci z ustawienia (``"5.39.69.152, 2001:41d0:8:8798::/64"``)."""
    result: list[ipaddress.IPv4Network | ipaddress.IPv6Network] = []
    for entry in re.split(r"[\s,;]+", text.strip()):
        if not entry:
            continue
        try:
            result.append(ipaddress.ip_network(entry, strict=False))
        except ValueError:
            logger.warning("Pośrednik sieci: „%s” nie jest adresem ani siecią — pomijam", entry)
    return tuple(result)


def interface_addresses(
    fib_trie: Path = FIB_TRIE, if_inet6: Path = IF_INET6
) -> set[ipaddress.IPv4Address | ipaddress.IPv6Address]:
    """Funkcja zwraca publiczne adresy interfejsów hosta, odczytane z plików jądra (bez programu
    ``ip``).

    IPv4: w drzewie tras każdy adres przypisany hostowi ma wpis ``/32 host LOCAL`` pod wierszem
    ``|-- adres``. IPv6: pierwsza kolumna wykazu to adres zapisany 32 cyframi szesnastkowymi.
    Adresy niepubliczne odpadają — te odrzuca już ``is_global``.
    """
    addresses: set[ipaddress.IPv4Address | ipaddress.IPv6Address] = set()
    with contextlib.suppress(OSError):
        last = ""
        for row in fib_trie.read_text(encoding="ascii", errors="replace").splitlines():
            fields = row.split()
            if fields[:1] == ["|--"] and len(fields) > 1:
                last = fields[1]
            elif fields[:3] == ["/32", "host", "LOCAL"]:
                with contextlib.suppress(ValueError):
                    addresses.add(ipaddress.IPv4Address(last))
    with contextlib.suppress(OSError):
        for row in if_inet6.read_text(encoding="ascii", errors="replace").splitlines():
            fields = row.split()
            if fields and re.fullmatch(r"[0-9a-fA-F]{32}", fields[0]):
                addresses.add(ipaddress.IPv6Address(int(fields[0], 16)))
    return {address for address in addresses if address.is_global}


@functools.cache
def own_addresses() -> tuple[ipaddress.IPv4Network | ipaddress.IPv6Network, ...]:
    """Adresy samego serwera, do których pośrednik nie łączy — odczytane raz, przy starcie.

    Ustawienie ``DANACO_NEXUS_2_PROXY_OWN_ADDRESSES`` podaje to, czego interfejsy nie pokazują
    w całości (na przykład całą pulę IPv6 serwera), a adresy interfejsów działają bez wpisywania
    adresu do konfiguracji — także po przeprowadzce na inny serwer.
    """
    own = (
        *network(get_settings().proxy_own_addresses),
        *(ipaddress.ip_network(address) for address in sorted(interface_addresses(), key=str)),
    )
    logger.info(
        "Pośrednik sieci: adresy serwera poza zasięgiem piaskownicy: %s",
        ", ".join(map(str, own)) or "brak",
    )
    return own


@functools.cache
def allowed_ports() -> frozenset[int]:
    """Funkcja zwraca porty z ustawienia ``DANACO_NEXUS_2_PROXY_PORTS`` — odczytane raz, przy
    starcie."""
    return ports(get_settings().proxy_ports)


def allowed(address: str) -> bool:
    """Czy wolno połączyć się z adresem IP: publiczny, nie rozgłoszeniowy i nie adres serwera."""
    try:
        ip = ipaddress.ip_address(address.split("%", 1)[0])
    except ValueError:
        return False
    if isinstance(ip, ipaddress.IPv6Address) and ip.ipv4_mapped is not None:
        ip = ip.ipv4_mapped
    if not ip.is_global or ip.is_multicast:
        return False
    return not any(ip in network for network in own_addresses())


class Denial(Exception):
    """Wyjątek oznacza cel poza zasięgiem piaskownicy (port spoza listy, adres niepubliczny albo
    nierozwiązywalny)."""

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
