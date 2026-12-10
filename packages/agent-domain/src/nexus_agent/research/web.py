# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/agent-domain/src/nexus_agent/research/web.py
# Responsibility:   Implements web.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl

"""Bezpieczne pobieranie stron WWW i wyszukiwanie w sieci.

Ochrona przed SSRF: dozwolone są tylko adresy http/https wskazujące publiczne
adresy IP. Sprawdzenie odbywa się przed każdym żądaniem (także po przekierowaniu),
a w produkcyjnym kliencie dodatkowo w chwili nawiązywania połączenia TCP – połączenie
idzie na już sprawdzony adres IP, więc podmiana DNS (DNS rebinding) nie pomaga.
"""

from __future__ import annotations

from html.parser import HTMLParser
from urllib.parse import parse_qs, urljoin, urlsplit

import httpx

from nexus_agent.research.web_extract import (
    HTML_TYPES,
    TEXT_TYPES,
    PageContent,
    decode_body,
    extract_html,
    normalize_text,
    pdf_text,
)
from nexus_agent.research.web_safety import (
    ACCEPT,
    MAX_REDIRECTS,
    USER_AGENT,
    FetchError,
    Resolver,
    check_url,
    safe_client,
    system_resolve,
)


def fetch_page(
    url: str,
    *,
    client: httpx.Client | None = None,
    resolve: Resolver = system_resolve,
    max_bytes: int = 8 * 1024 * 1024,
    max_chars: int = 200_000,
    timeout: float = 30,
) -> PageContent:
    """Pobiera stronę (HTML, PDF, tekst) z ochroną przed SSRF i limitem rozmiaru."""
    own_client = client is None
    client = client or safe_client(timeout, resolve)
    current = url.strip()
    try:
        for _hop in range(MAX_REDIRECTS + 1):
            check_url(current, resolve)
            try:
                with client.stream(
                    "GET", current, headers={"User-Agent": USER_AGENT, "Accept": ACCEPT}
                ) as response:
                    if response.is_redirect:
                        location = response.headers.get("location", "")
                        if not location:
                            raise FetchError("Przekierowanie bez adresu docelowego.")
                        current = urljoin(str(response.url), location)
                        continue
                    if response.status_code >= 400:
                        raise FetchError(f"Serwer odpowiedział błędem HTTP {response.status_code}.")
                    chunks: list[bytes] = []
                    size = 0
                    truncated = False
                    for chunk in response.iter_bytes():
                        chunks.append(chunk)
                        size += len(chunk)
                        if size >= max_bytes:
                            truncated = True
                            break
                    body = b"".join(chunks)[:max_bytes]
                    content_type = response.headers.get("content-type", "").lower()
                    status = response.status_code
                    final_url = str(response.url)
            except httpx.TimeoutException as error:
                raise FetchError("Przekroczono czas oczekiwania na odpowiedź serwera.") from error
            except httpx.HTTPError as error:
                raise FetchError(f"Błąd połączenia: {error}") from error
            return _page(url, final_url, status, content_type, body, truncated, max_chars)
        raise FetchError("Zbyt wiele przekierowań.")
    finally:
        if own_client:
            client.close()


def _page(
    url: str,
    final_url: str,
    status: int,
    content_type: str,
    body: bytes,
    truncated: bool,
    max_chars: int,
) -> PageContent:
    page = PageContent(
        url=url, final_url=final_url, status=status, content_type=content_type.split(";")[0]
    )
    page.size_bytes = len(body)
    sniff = body[:1024].lstrip().lower()
    if "application/pdf" in content_type or body[:5] == b"%PDF-":
        if truncated:
            raise FetchError("Plik PDF przekracza limit rozmiaru.")
        page.text, page.title = pdf_text(body)
        page.content_type = "application/pdf"
    elif content_type.startswith(HTML_TYPES) or sniff.startswith((b"<!doctype html", b"<html")):
        data = extract_html(decode_body(body, content_type), final_url)
        for key in (
            "title",
            "description",
            "site_name",
            "author",
            "published",
            "language",
            "canonical",
        ):
            setattr(page, key, data[key])
        page.text = data["text"]
        page.links = data["links"]
    elif content_type.startswith((*TEXT_TYPES, "text/")):
        page.text = normalize_text(decode_body(body, content_type))
    else:
        raise FetchError(f"Nieobsługiwany rodzaj treści: {content_type or 'nieznany'}.")
    if not page.title:
        page.title = urlsplit(final_url).hostname or final_url
    if len(page.text) > max_chars:
        page.text = page.text[:max_chars]
        truncated = True
    page.truncated = truncated
    return page


# Sekcja obejmuje Wyszukiwanie w sieci (zapas, gdy wbudowane WebSearch jest niedostępne).


class _DuckDuckGoParser(HTMLParser):
    """Funkcja zwraca wyniki strony html.duckduckgo.com: tytuł, adres, fragment."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.results: list[dict[str, str]] = []
        self._field: str | None = None

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attributes = {key: (value or "") for key, value in attrs}
        classes = attributes.get("class", "").split()
        if tag == "a" and "result__a" in classes:
            self.results.append(
                {"title": "", "url": _unwrap_ddg(attributes.get("href", "")), "snippet": ""}
            )
            self._field = "title"
        elif tag in {"a", "div", "td"} and "result__snippet" in classes and self.results:
            self._field = "snippet"

    def handle_endtag(self, tag: str) -> None:
        if tag in {"a", "div", "td"}:
            self._field = None

    def handle_data(self, data: str) -> None:
        if self._field and self.results:
            self.results[-1][self._field] += data


def _unwrap_ddg(href: str) -> str:
    if href.startswith("//"):
        href = "https:" + href
    parts = urlsplit(href)
    if (
        parts.hostname
        and parts.hostname.endswith("duckduckgo.com")
        and parts.path.startswith("/l/")
    ):
        target = parse_qs(parts.query).get("uddg", [""])[0]
        return target or href
    return href


def web_search(
    query: str,
    limit: int = 10,
    *,
    client: httpx.Client | None = None,
    searxng_url: str = "",
    timeout: float = 20,
) -> list[dict[str, str]]:
    """Funkcja wyszukuje w sieci: SearXNG (jeśli skonfigurowany) albo DuckDuckGo w wersji HTML."""
    own_client = client is None
    client = client or httpx.Client(
        timeout=timeout, headers={"User-Agent": USER_AGENT}, follow_redirects=True
    )
    try:
        if searxng_url:
            response = client.get(
                f"{searxng_url.rstrip('/')}/search",
                params={"q": query, "format": "json", "language": "all"},
            )
            response.raise_for_status()
            items = response.json().get("results", [])
            results = [
                {
                    "title": item.get("title", ""),
                    "url": item.get("url", ""),
                    "snippet": item.get("content", ""),
                }
                for item in items
            ]
        else:
            response = client.post(
                "https://html.duckduckgo.com/html/", data={"q": query, "kl": "pl-pl"}
            )
            response.raise_for_status()
            parser = _DuckDuckGoParser()
            parser.feed(response.text)
            results = parser.results
    except (httpx.HTTPError, ValueError) as error:
        raise FetchError(f"Wyszukiwarka jest niedostępna: {error}") from error
    finally:
        if own_client:
            client.close()
    cleaned = []
    for item in results:
        url = item["url"].strip()
        if not url.startswith(("http://", "https://")) or any(
            entry["url"] == url for entry in cleaned
        ):
            continue
        cleaned.append(
            {
                "title": " ".join(item["title"].split())[:300],
                "url": url[:1000],
                "snippet": " ".join(item["snippet"].split())[:500],
            }
        )
        if len(cleaned) >= limit:
            break
    return cleaned

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
