# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           tools/release-pipeline/src/nexus_releases/gate/checks/language.py
# Responsibility:   Implements language.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Kontrola „Język tekstów publicznych”: język tekstów publicznych (LanguageTool)."""

from __future__ import annotations

import json
import os
import urllib.error
import urllib.parse
import urllib.request
from html.parser import HTMLParser

from ..context import Context
from ..registry import check
from ..result import Outcome
from .pages import load_pages, preview_server

SERVICE_URL = "http://127.0.0.1:8081"
URL_VARIABLE = "DANACO_NEXUS_2_RELEASES_LANGUAGETOOL_URL"
LANGUAGE = "pl-PL"
SKIPPED_TAGS = {"script", "style", "code", "pre", "noscript", "svg"}
TIMEOUT_S = 120


class _TextExtractor(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.fragments: list[str] = []
        self._skip_depth = 0

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag in SKIPPED_TAGS:
            self._skip_depth += 1

    def handle_endtag(self, tag: str) -> None:
        if tag in SKIPPED_TAGS and self._skip_depth:
            self._skip_depth -= 1

    def handle_data(self, data: str) -> None:
        if not self._skip_depth and data.strip():
            self.fragments.append(data.strip())


def page_text(html: str) -> str:
    """Funkcja zwraca widoczny tekst strony bez skryptów, stylów i bloków kodu."""
    parser = _TextExtractor()
    parser.feed(html)
    return "\n".join(parser.fragments)


def language_errors(service_url: str, text: str) -> list[str]:
    data = urllib.parse.urlencode({"language": LANGUAGE, "text": text}).encode()
    request = urllib.request.Request(f"{service_url}/v2/check", data=data)  # noqa: S310
    with urllib.request.urlopen(request, timeout=TIMEOUT_S) as response:  # noqa: S310
        result = json.loads(response.read())
    return [
        f"{hit['rule']['id']}: {hit['message']} (`{hit['context']['text'].strip()}`)"
        for hit in result["matches"]
    ]


def _fetch(url: str) -> str:
    with urllib.request.urlopen(url, timeout=TIMEOUT_S) as response:  # noqa: S310
        return response.read().decode("utf-8", errors="replace")


@check(23, "Język tekstów publicznych", profiles={"web"})
def language(context: Context) -> Outcome:
    pages = load_pages(context)
    if pages is None:
        return Outcome.skipped("brak [accessibility] paths")
    service = os.environ.get(URL_VARIABLE, SERVICE_URL)
    urls = [pages.url.rstrip("/") + path for path in (pages.public or pages.paths)]
    errors: list[str] = []
    with preview_server(context, pages):
        for url in urls:
            try:
                errors += [f"{url}: {b}" for b in language_errors(service, page_text(_fetch(url)))]
            except (urllib.error.URLError, OSError) as error:
                message = f"usługa {service} niedostępna ({error}); wynik nie jest sprawdzony"
                if context.event == "push":
                    return Outcome.red("LanguageTool", [message])
                return Outcome.from_notes("LanguageTool", [], warnings=[message])
    if context.event == "push":
        return Outcome.from_notes("LanguageTool", errors, pages=len(urls), errors=len(errors))
    return Outcome.from_notes(
        "LanguageTool", [], warnings=errors, pages=len(urls), errors=len(errors)
    )

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
