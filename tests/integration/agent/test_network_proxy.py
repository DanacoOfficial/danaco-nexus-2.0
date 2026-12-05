# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           tests/integration/agent/test_network_proxy.py
# Responsibility:   Implements test_network_proxy.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl

"""Pośrednik sieci programów: dozwolone adresy i porty, reguły z ustawień i adresy
własne serwera."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest
from nexus_agent.sandbox import (
    network_policy,
    network_proxy,
)

from support.harness import ToolHarness
from support.programs import call, requires_sandbox
from support.scans import requires_program

# --- sieć przez pośrednika --------------------------------------------------------------------


@pytest.mark.parametrize(
    ("address", "permitted"),
    [
        ("8.8.8.8", True),
        ("2606:4700:4700::1111", True),
        ("127.0.0.1", False),
        ("::1", False),
        ("::ffff:127.0.0.1", False),
        ("10.1.2.3", False),
        ("192.168.0.10", False),
        ("172.16.5.5", False),
        ("169.254.169.254", False),
        ("100.64.0.1", False),
        ("fc00::1", False),
        ("224.0.0.1", False),
        ("nie-adres", False),
    ],
)
def test_proxy_admits_only_public_addresses(address: str, permitted: bool) -> None:
    from nexus_agent.sandbox.network_policy import allowed

    assert allowed(address) is permitted


@requires_sandbox
@requires_program("curl")
def test_proxy_refuses_server_services_and_private_networks(harness: ToolHarness) -> None:
    """Program w piaskownicy nie dosięgnie bazy, Qdranta ani API — ani wprost, ani
    przez pośrednika."""
    script = (
        "curl -sS --noproxy '' -x http://127.0.0.1:3128 -o /dev/null -w '%{http_code}\\n' "
        "http://127.0.0.1:8930/api/health; "
        "curl -sS -o /dev/null https://10.1.2.3/ 2>&1 | grep -o 'response 403' || echo przeszlo; "
        "(exec 3<>/dev/tcp/1.1.1.1/443) 2>/dev/null && echo bezposrednio || echo brak"
    )
    result = call(harness, "run_program", command="bash", arguments=["-c", script])
    assert result.data["wyjscie"].split() == ["403", "response", "403", "brak"]


@requires_sandbox
@requires_program("curl")
def test_proxy_passes_traffic_to_allowed_addresses(
    harness: ToolHarness, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Droga przez pośrednika działa — test na lokalnym serwerze, żeby nie zależał od internetu."""
    import http.server
    import threading

    (tmp_path / "strona.txt").write_text("z sieci", encoding="utf-8")

    def handler(*a: Any, **k: Any) -> http.server.SimpleHTTPRequestHandler:
        return http.server.SimpleHTTPRequestHandler(*a, directory=str(tmp_path), **k)

    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    monkeypatch.setattr(network_policy, "allowed", lambda address: address == "127.0.0.1")
    port = server.server_address[1]
    # Serwer testowy słucha na porcie losowym, a pośrednik łączy tylko z portami z listy (KR-2).
    monkeypatch.setattr(network_policy, "allowed_ports", lambda: frozenset({port}))
    try:
        script = (
            f"curl -sS --noproxy '' -x http://127.0.0.1:3128 http://127.0.0.1:{port}/strona.txt; "
            f"echo; "
            f"curl -sS --noproxy '' -p -x http://127.0.0.1:3128 http://127.0.0.1:{port}/strona.txt"
        )
        result = call(harness, "run_program", command="bash", arguments=["-c", script])
    finally:
        server.shutdown()
    assert result.data["wyjscie"].splitlines() == ["z sieci", "z sieci"], (
        "zwykłe HTTP i tunel CONNECT"
    )


# --- reguły pośrednika: porty z listy i adresy samego serwera (KR-2) --------------------------


SERVER_ADDRESSES = "5.39.69.152, 2001:41d0:8:8798::/64"


@pytest.mark.parametrize(
    ("address", "permitted"),
    [
        ("5.39.69.152", False),
        ("::ffff:5.39.69.152", False),
        ("2001:41d0:8:8798::1", False),
        ("2001:41d0:8:8798:ffff::25", False),
        ("5.39.69.153", True),
        ("2001:41d0:8:8799::1", True),
        ("8.8.8.8", True),
        ("127.0.0.1", False),
    ],
)
def test_proxy_refuses_server_own_addresses(
    address: str, permitted: bool, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Adres serwera jest publiczny, a słuchają na nim usługi otwarte na wszystkich adresach
    (poczta)."""

    monkeypatch.setattr(
        network_policy, "own_addresses", lambda: network_policy.network(SERVER_ADDRESSES)
    )
    assert network_policy.allowed(address) is permitted


def test_rules_from_settings_reject_invalid_entries() -> None:
    from nexus_agent.config import Settings

    assert network_policy.ports(Settings().proxy_ports) == {80, 443}
    assert network_policy.ports("443; 8443 0 70000 http") == {443, 8443}
    assert network_policy.ports("") == frozenset()
    assert [
        str(network) for network in network_policy.network(f"{SERVER_ADDRESSES}, nie-adres")
    ] == [
        "5.39.69.152/32",
        "2001:41d0:8:8798::/64",
    ]


def test_interface_addresses_from_kernel_files(tmp_path: Path) -> None:
    """Adresy hosta czytane z /proc bez programu ``ip``; niepubliczne odpadają."""

    fib_trie = tmp_path / "fib_trie"
    fib_trie.write_text(
        "Main:\n"
        "  +-- 0.0.0.0/0 3 0 5\n"
        "     |-- 0.0.0.0\n"
        "        /0 universe UNICAST\n"
        "     |-- 5.39.69.152\n"
        "        /32 host LOCAL\n"
        "     |-- 5.39.69.255\n"
        "        /32 link BROADCAST\n"
        "     |-- 127.0.0.1\n"
        "        /32 host LOCAL\n",
        encoding="ascii",
    )
    if_inet6 = tmp_path / "if_inet6"
    if_inet6.write_text(
        "00000000000000000000000000000001 01 80 10 80       lo\n"
        "200141d0000887980000000000000001 02 40 00 80     eno1\n"
        "fe80000000000000021122fffe334455 02 40 20 80     eno1\n",
        encoding="ascii",
    )
    addresses = {str(address) for address in network_policy.interface_addresses(fib_trie, if_inet6)}
    assert addresses == {"5.39.69.152", "2001:41d0:8:8798::1"}
    assert network_policy.interface_addresses(tmp_path / "brak", tmp_path / "brak") == set()


def _ask_proxy(socket_path: Path, task: bytes) -> str:
    import socket

    with socket.socket(socket.AF_UNIX) as connection:
        connection.settimeout(10)
        connection.connect(str(socket_path))
        connection.sendall(task)
        response = b""
        while chunk := connection.recv(4096):
            response += chunk
    return response.decode("utf-8", "replace")


@pytest.mark.parametrize(
    "task",
    [
        b"CONNECT example.com:25 HTTP/1.1\r\nHost: example.com:25\r\n\r\n",
        b"CONNECT example.com:8443 HTTP/1.1\r\nHost: example.com:8443\r\n\r\n",
        b"GET http://example.com:8080/ HTTP/1.1\r\nHost: example.com:8080\r\n\r\n",
    ],
)
def test_proxy_refuses_ports_outside_list(task: bytes, monkeypatch: pytest.MonkeyPatch) -> None:
    """Port sprawdzany jest przed rozwiązaniem nazwy — test nie potrzebuje sieci ani bwrap."""

    monkeypatch.setattr(network_policy, "allowed_ports", lambda: frozenset({80, 443}))
    monkeypatch.setattr(network_policy, "own_addresses", tuple)
    with network_proxy.Join() as join:
        response = _ask_proxy(join.sock, task)
    assert response.startswith("HTTP/1.1 403"), response
    assert "jest zablokowany" in response and "80, 443" in response
    assert not join.directory.exists(), "zamknięte łącze sprząta swój katalog"

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
