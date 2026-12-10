# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/agent-domain/tests/research/test_web.py
# Responsibility:   Implements test_web.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-10
# License:          see the LICENSE file or https://www.danaco-group.pl

"""Pobieranie stron z ochroną przed SSRF, przekierowania, limity i wyszukiwanie w sieci."""

from __future__ import annotations

import socket
from typing import Any

import httpcore
import httpx
import pymupdf
import pytest

from nexus_agent.research import web_safety
from nexus_agent.research.web import fetch_page, web_search
from nexus_agent.research.web_safety import (
    BlockedAddressError,
    FetchError,
    check_url,
    is_public_ip,
    safe_client,
    system_resolve,
)

PUBLIC = "93.184.216.34"


def public(_host: str, _port: int) -> list[str]:
    return [PUBLIC]


@pytest.mark.parametrize(
    ("address", "expected"),
    [
        (PUBLIC, True),
        ("10.0.0.1", False),
        ("127.0.0.1", False),
        ("169.254.169.254", False),
        ("224.0.0.1", False),
        ("::ffff:10.0.0.1", False),
        ("::ffff:93.184.216.34", True),
        ("64:ff9b::a00:1", False),
        ("2002:0a00:0001::", False),
        ("fe80::1%eth0", False),
        ("nie-adres", False),
    ],
)
def test_is_public_ip(address: str, expected: bool) -> None:
    assert is_public_ip(address) is expected


@pytest.mark.parametrize(
    ("url", "message"),
    [
        ("ftp://example.org/plik", "http"),
        ("https://user:haslo@example.org/", "logowania"),
        ("https:///bez-hosta", "nazwy serwera"),
        ("http://localhost:8080/", "niedozwolony"),
        ("http://drukarka.local/", "niedozwolony"),
        ("http://2130706433/", "niedozwolony"),
        ("http://0x7f.1/", "niedozwolony"),
        ("http://[::1]/", "prywatną"),
        ("http://example.org:99999/", "Nieprawidłowy"),
    ],
)
def test_check_url_rejects_unsafe_addresses(url: str, message: str) -> None:
    with pytest.raises(BlockedAddressError, match=message):
        check_url(url, public)


def test_check_url_resolves_names_and_blocks_private_answers() -> None:
    assert check_url("  https://example.org/a  ", public) == "https://example.org/a"
    with pytest.raises(BlockedAddressError, match="10.1.2.3"):
        check_url("https://rebind.example/", lambda _h, _p: [PUBLIC, "10.1.2.3"])
    with pytest.raises(FetchError, match="odnaleźć"):
        check_url("https://pusty.example/", lambda _h, _p: [])


def test_system_resolve_maps_lookup_errors(monkeypatch: pytest.MonkeyPatch) -> None:
    infos = [(socket.AF_INET, socket.SOCK_STREAM, 6, "", (PUBLIC, 80))] * 2
    monkeypatch.setattr(web_safety.socket, "getaddrinfo", lambda *_a, **_k: infos)
    assert system_resolve("example.org", 80) == [PUBLIC]

    def failing(*_args: Any, **_kwargs: Any) -> list[Any]:
        raise socket.gaierror("brak")

    monkeypatch.setattr(web_safety.socket, "getaddrinfo", failing)
    with pytest.raises(FetchError, match="example.org"):
        system_resolve("example.org", 80)


def test_safe_backend_connects_only_to_checked_addresses(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    attempts: list[str] = []

    def connect(_self: Any, host: str, *_args: Any) -> Any:
        attempts.append(host)
        raise httpcore.ConnectError("odmowa")

    monkeypatch.setattr(httpcore.SyncBackend, "connect_tcp", connect)
    backend = web_safety._SafeBackend(lambda _h, _p: [PUBLIC, "93.184.216.35"])
    with pytest.raises(httpcore.ConnectError, match="odmowa"):
        backend.connect_tcp("example.org", 443)
    assert attempts == [PUBLIC, "93.184.216.35"]
    private = web_safety._SafeBackend(lambda _h, _p: ["192.168.1.1"])
    with pytest.raises(BlockedAddressError):
        private.connect_tcp("example.org", 443)


def test_safe_client_ignores_environment_and_redirects() -> None:
    with safe_client(timeout=5, resolve=public) as client:
        assert client.follow_redirects is False and client.trust_env is False
        assert client.timeout.connect == 5
        assert "DanacoNexus" in client.headers["User-Agent"]


def _client(handler: Any) -> httpx.Client:
    return httpx.Client(transport=httpx.MockTransport(handler))


HTML = "<html><head><title>Strona</title></head><body><p>Treść strony</p></body></html>"


def test_fetch_page_follows_safe_redirects_and_extracts_html() -> None:
    def handle(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/stary":
            return httpx.Response(301, headers={"location": "/nowy"})
        return httpx.Response(
            200, headers={"content-type": "text/html; charset=utf-8"}, text=HTML
        )

    with _client(handle) as client:
        page = fetch_page("https://example.org/stary", client=client, resolve=public)
    assert page.final_url == "https://example.org/nowy"
    assert page.title == "Strona" and page.text == "Treść strony"
    assert page.content_type == "text/html" and page.truncated is False


def test_fetch_page_blocks_redirect_to_private_network() -> None:
    def resolve(host: str, _port: int) -> list[str]:
        return ["10.0.0.5"] if host == "wewnetrzny.example" else [PUBLIC]

    def handle(_request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            302, headers={"location": "http://wewnetrzny.example/admin"}
        )

    with _client(handle) as client:
        with pytest.raises(BlockedAddressError):
            fetch_page("https://example.org/", client=client, resolve=resolve)


@pytest.mark.parametrize(
    ("response", "message"),
    [
        (httpx.Response(302), "bez adresu"),
        (httpx.Response(404), "HTTP 404"),
        (
            httpx.Response(
                200, headers={"content-type": "image/png"}, content=b"\x89PNG"
            ),
            "Nieobsługiwany",
        ),
    ],
)
def test_fetch_page_reports_bad_responses(
    response: httpx.Response, message: str
) -> None:
    with _client(lambda _request: response) as client:
        with pytest.raises(FetchError, match=message):
            fetch_page("https://example.org/", client=client, resolve=public)


def test_fetch_page_limits_redirects_and_maps_transport_errors() -> None:
    with _client(
        lambda request: httpx.Response(302, headers={"location": str(request.url)})
    ) as client:
        with pytest.raises(FetchError, match="przekierowań"):
            fetch_page("https://example.org/petla", client=client, resolve=public)

    def timeout(_request: httpx.Request) -> httpx.Response:
        raise httpx.ReadTimeout("wolno")

    with _client(timeout) as client:
        with pytest.raises(FetchError, match="czas"):
            fetch_page("https://example.org/", client=client, resolve=public)

    def broken(_request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("zerwane")

    with _client(broken) as client:
        with pytest.raises(FetchError, match="Błąd połączenia"):
            fetch_page("https://example.org/", client=client, resolve=public)


def test_fetch_page_truncates_text_and_bytes() -> None:
    text = "wiersz tekstu\n" * 1000
    with _client(
        lambda _r: httpx.Response(
            200, headers={"content-type": "text/plain"}, text=text
        )
    ) as client:
        page = fetch_page(
            "https://example.org/a.txt", client=client, resolve=public, max_chars=50
        )
        assert (
            len(page.text) == 50
            and page.truncated is True
            and page.title == "example.org"
        )
        limited = fetch_page(
            "https://example.org/a.txt", client=client, resolve=public, max_bytes=100
        )
        assert limited.size_bytes == 100 and limited.truncated is True


def test_fetch_page_reads_pdf_and_refuses_truncated_pdf() -> None:
    document = pymupdf.open()
    document.new_page().insert_text((72, 72), "Raport roczny")
    body = document.tobytes()
    document.close()
    with _client(
        lambda _r: httpx.Response(
            200, headers={"content-type": "application/octet-stream"}, content=body
        )
    ) as client:
        page = fetch_page("https://example.org/r", client=client, resolve=public)
        assert page.content_type == "application/pdf" and "Raport roczny" in page.text
        with pytest.raises(FetchError, match="PDF"):
            fetch_page(
                "https://example.org/r", client=client, resolve=public, max_bytes=200
            )


def test_fetch_page_sniffs_html_without_content_type(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    closed: list[bool] = []

    class Client(httpx.Client):
        def close(self) -> None:
            closed.append(True)
            super().close()

    monkeypatch.setattr(
        "nexus_agent.research.web.safe_client",
        lambda _timeout, _resolve: Client(
            transport=httpx.MockTransport(
                lambda _r: httpx.Response(200, content=b"<!DOCTYPE html><p>x</p>")
            )
        ),
    )
    page = fetch_page("https://example.org/", resolve=public)
    assert page.text == "x" and closed == [True]


DDG = """
<div class="result"><a class="result__a" href="//duckduckgo.com/l/?uddg=https%3A%2F%2Fwww.gov.pl%2Fa">Rząd  RP</a>
<a class="result__snippet">Oficjalny   serwis</a></div>
<div class="result"><a class="result__a" href="https://example.org/b">Przykład</a><td class="result__snippet">Opis</td></div>
<div class="result"><a class="result__a" href="https://example.org/b">Duplikat</a></div>
<div class="result"><a class="result__a" href="javascript:alert(1)">Zły</a></div>
<div class="result"><a class="result__a" href="https://duckduckgo.com/l/?x=1">Bez celu</a></div>
"""


def test_web_search_duckduckgo_unwraps_links_and_deduplicates() -> None:
    seen: list[httpx.Request] = []

    def handle(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        return httpx.Response(200, text=DDG)

    with _client(handle) as client:
        results = web_search("rząd", limit=5, client=client)
    assert [item["url"] for item in results] == [
        "https://www.gov.pl/a",
        "https://example.org/b",
        "https://duckduckgo.com/l/?x=1",
    ]
    assert results[0] == {
        "title": "Rząd RP",
        "url": "https://www.gov.pl/a",
        "snippet": "Oficjalny serwis",
    }
    assert seen[0].method == "POST" and b"kl=pl-pl" in seen[0].content
    with _client(handle) as client:
        assert len(web_search("rząd", limit=1, client=client)) == 1


def test_web_search_searxng_and_errors(monkeypatch: pytest.MonkeyPatch) -> None:
    payload = {
        "results": [
            {"title": "A", "url": "https://a.pl", "content": "opis"},
            {"url": "ftp://x"},
        ]
    }
    with _client(lambda _r: httpx.Response(200, json=payload)) as client:
        results = web_search("q", client=client, searxng_url="https://szukaj.example/")
    assert results == [{"title": "A", "url": "https://a.pl", "snippet": "opis"}]
    with _client(lambda _r: httpx.Response(503)) as client:
        with pytest.raises(FetchError, match="niedostępna"):
            web_search("q", client=client)

    original = httpx.Client
    empty = httpx.MockTransport(lambda _r: httpx.Response(200, text=""))
    monkeypatch.setattr(
        "nexus_agent.research.web.httpx.Client",
        lambda **_kwargs: original(transport=empty),
    )
    assert web_search("q") == []


# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
