# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/agent-domain/src/nexus_agent/research/web_extract.py
# Responsibility:   Implements web_extract.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl

"""Wydobywanie treści, metadanych i odsyłaczy ze stron HTML i dokumentów PDF."""

from __future__ import annotations

import re
from dataclasses import asdict, dataclass, field
from html import unescape
from html.parser import HTMLParser
from typing import Any
from urllib.parse import urljoin

from nexus_agent.research.web_safety import FetchError

TEXT_TYPES = (
    "text/plain",
    "text/markdown",
    "text/csv",
    "application/json",
    "text/xml",
    "application/xml",
)


HTML_TYPES = ("text/html", "application/xhtml+xml")


MAX_LINKS = 40


@dataclass(slots=True)
class PageContent:
    """Klasa przechowuje treść pobranej strony (tekst i metadane)."""

    url: str
    final_url: str
    status: int
    content_type: str
    title: str = ""
    description: str = ""
    site_name: str = ""
    author: str = ""
    published: str = ""
    language: str = ""
    canonical: str = ""
    text: str = ""
    truncated: bool = False
    size_bytes: int = 0
    links: list[dict[str, str]] = field(default_factory=list)

    def as_dict(self) -> dict[str, Any]:
        """Metoda zwraca słownik do wyniku narzędzia / odpowiedzi API."""
        return asdict(self)


# Sekcja obejmuje Wydobywanie tekstu z HTML.

SKIP_TAGS = frozenset(
    {
        "script",
        "style",
        "noscript",
        "svg",
        "template",
        "iframe",
        "nav",
        "footer",
        "aside",
        "form",
        "button",
    }
    | {"select", "canvas", "object", "dialog", "math", "head"}
)


SKIP_ROLES = frozenset(
    {"navigation", "banner", "contentinfo", "complementary", "search", "menu", "dialog"}
)


# Stała wymienia klasy i identyfikatory elementów pomocniczych (menu, stopki, listy języków, spisy
# treści, reklamy).
BOILERPLATE = re.compile(
    r"^(nav|navbar|navigation|menu|menubar|sidebar|breadcrumbs?|cookies?|cookie[-_].*|consent.*|footer|"
    r"site-header|lang|languages?|interlanguage.*|share|sharing|social.*|related|advert.*|ads?|banner|"
    r"popup|modal|newsletter|subscribe|comments?|toc|noprint|navbox|catlinks|printfooter|mw-editsection|"
    r"mw-jump-link|mw-portlet.*|vector-dropdown|vector-toc|vector-menu.*|vector-header.*|"
    r"vector-page-toolbar|vector-sticky-header|sr-only|visually-hidden|screen-reader-text|skip-link)$",
    re.IGNORECASE,
)


BLOCK_TAGS = frozenset(
    {
        "p",
        "div",
        "section",
        "article",
        "main",
        "header",
        "tr",
        "table",
        "ul",
        "ol",
        "dl",
        "dt",
        "dd",
    }
    | {
        "blockquote",
        "pre",
        "figure",
        "figcaption",
        "h1",
        "h2",
        "h3",
        "h4",
        "h5",
        "h6",
        "li",
    }
)
# Komórki tabeli (`td`, `th`) nie są blokami: wiersz `tr` daje jeden wiersz tekstu
# „| komórka | komórka”, więc agent widzi układ tabeli.


VOID_TAGS = frozenset(
    {
        "br",
        "hr",
        "img",
        "meta",
        "link",
        "input",
        "source",
        "wbr",
        "area",
        "base",
        "col",
        "embed",
        "track",
    }
)


META_KEYS = {
    "description": "description",
    "og:description": "description",
    "twitter:description": "description",
    "og:title": "og_title",
    "og:site_name": "site_name",
    "author": "author",
    "article:author": "author",
    "citation_author": "author",
    "article:published_time": "published",
    "citation_publication_date": "published",
    "date": "published",
    "dc.date": "published",
    "citation_title": "og_title",
}


def _is_boilerplate(tag: str, attributes: dict[str, str]) -> bool:
    if tag in SKIP_TAGS or attributes.get("aria-hidden") == "true" or "hidden" in attributes:
        return True
    if attributes.get("role", "").lower() in SKIP_ROLES:
        return True
    tokens = attributes.get("class", "").split() + attributes.get("id", "").split()
    return any(BOILERPLATE.match(token) for token in tokens)


class _HtmlExtractor(HTMLParser):
    """Klasa jest parserem HTML, który zbiera tekst głównej treści, metadane i odnośniki.

    Otwarte elementy są na stosie, więc brakujące znaczniki zamykające (częste w HTML)
    nie psują pomijania menu, stopek i innych elementów pomocniczych.
    """

    def __init__(self, base_url: str) -> None:
        super().__init__(convert_charrefs=True)
        self.base_url = base_url
        self.stack: list[tuple[str, bool]] = []
        self.skip_depth = 0
        self.in_title = False
        self.title = ""
        self.meta: dict[str, str] = {}
        self.language = ""
        self.canonical = ""
        self.links: list[dict[str, str]] = []
        self._link_href: str | None = None
        self._link_text: list[str] = []
        # Osobne bufory: cała strona, <article> i <main> – wybierany jest najlepszy.
        self.parts: dict[str, list[str]] = {"body": [], "article": [], "main": []}
        self.depth = {"article": 0, "main": 0}

    def _emit(self, text: str) -> None:
        self.parts["body"].append(text)
        for zone in ("article", "main"):
            if self.depth[zone]:
                self.parts[zone].append(text)

    def _head_element(self, tag: str, attributes: dict[str, str]) -> bool:
        if tag == "html" and attributes.get("lang"):
            self.language = attributes["lang"][:20]
        if tag == "meta":
            key = (attributes.get("property") or attributes.get("name") or "").lower()
            target = META_KEYS.get(key)
            content = " ".join(attributes.get("content", "").split())
            if target and content and target not in self.meta:
                self.meta[target] = content[:1000]
            return True
        if tag == "link":
            if "canonical" in attributes.get("rel", "").lower().split():
                self.canonical = urljoin(self.base_url, attributes.get("href", ""))
            return True
        if tag == "title":
            self.in_title = not self.title
            return True
        return False

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attributes = {key.lower(): (value or "") for key, value in attrs}
        if self._head_element(tag, attributes):
            return
        if tag in VOID_TAGS:
            if tag in {"br", "hr"} and not self.skip_depth:
                self._emit("\n")
            return
        skip = _is_boilerplate(tag, attributes)
        self.stack.append((tag, skip))
        if skip:
            self.skip_depth += 1
        if self.skip_depth:
            return
        if tag in self.depth:
            self.depth[tag] += 1
        if tag == "a":
            href = attributes.get("href", "")
            self._link_href = urljoin(self.base_url, href) if href else None
            self._link_text = []
        if tag in BLOCK_TAGS:
            self._emit("\n")
        if tag in {"h1", "h2", "h3", "h4"}:
            self._emit("#" * int(tag[1]) + " ")
        elif tag == "li":
            self._emit("- ")
        elif tag in {"td", "th"}:
            self._emit(" | ")

    def _close(self, tag: str, skip: bool) -> None:
        if skip:
            self.skip_depth -= 1
            return
        if self.skip_depth:
            return
        if tag == "a" and self._link_href is not None:
            text = " ".join("".join(self._link_text).split())
            href = self._link_href.split("#", 1)[0]
            if text and href.startswith(("http://", "https://")) and len(self.links) < MAX_LINKS:
                if all(link["url"] != href for link in self.links):
                    self.links.append({"text": text[:150], "url": href[:1000]})
            self._link_href = None
        if self.depth.get(tag):
            self.depth[tag] -= 1
        if tag in BLOCK_TAGS:
            self._emit("\n")

    def handle_endtag(self, tag: str) -> None:
        if tag == "title":
            self.in_title = False
            return
        if tag in VOID_TAGS or all(name != tag for name, _skip in self.stack):
            return
        while self.stack:
            name, skip = self.stack.pop()
            self._close(name, skip)
            if name == tag:
                break

    def handle_data(self, data: str) -> None:
        if self.in_title:
            self.title += data
            return
        if self.skip_depth:
            return
        if self._link_href is not None:
            self._link_text.append(data)
        self._emit(data)


LIST_LINE = re.compile(r"^(- |\| )")


def normalize_text(text: str) -> str:
    """Porządkuje białe znaki: pojedyncze spacje w wierszach, najwyżej jeden pusty wiersz,
    bez pustych wierszy między kolejnymi punktami listy."""
    lines = [" ".join(line.split()) for line in text.replace("\r", "\n").split("\n")]
    lines = [line for line in lines if line not in {"#", "##", "###", "####", "-", "|"}]
    cleaned: list[str] = []
    for index, line in enumerate(lines):
        if not line:
            if not cleaned or not cleaned[-1]:
                continue
            following = next((item for item in lines[index + 1 :] if item), "")
            if LIST_LINE.match(cleaned[-1]) and LIST_LINE.match(following):
                continue
        cleaned.append(line)
    return "\n".join(cleaned).strip()


def extract_html(html: str, base_url: str) -> dict[str, Any]:
    """Funkcja zwraca tytuł, metadane, główny tekst i odnośniki strony HTML."""
    parser = _HtmlExtractor(base_url)
    try:
        parser.feed(html)
        parser.close()
    except Exception:  # noqa: BLE001, S110 - uszkodzony HTML: zostaje to, co odczytano
        pass
    texts = {zone: normalize_text("".join(parts)) for zone, parts in parser.parts.items()}
    text = texts["body"]
    for zone in ("article", "main"):
        if len(texts[zone]) >= 400:
            text = texts[zone]
            break
    title = " ".join(unescape(parser.title).split()) or parser.meta.get("og_title", "")
    return {
        "title": title[:500],
        "description": parser.meta.get("description", ""),
        "site_name": parser.meta.get("site_name", ""),
        "author": parser.meta.get("author", ""),
        "published": parser.meta.get("published", ""),
        "language": parser.language,
        "canonical": parser.canonical,
        "text": text,
        "links": parser.links,
    }


def _charset(content_type: str, head: bytes) -> str:
    match = re.search(r"charset=[\"']?([\w.:-]+)", content_type, re.IGNORECASE)
    if match:
        return match.group(1)
    meta = re.search(rb"<meta[^>]+charset=[\"']?([\w.:-]+)", head[:4096], re.IGNORECASE)
    return meta.group(1).decode("ascii", "ignore") if meta else "utf-8"


def decode_body(body: bytes, content_type: str) -> str:
    """Dekoduje treść według nagłówka lub znacznika <meta charset> (domyślnie UTF-8)."""
    charset = _charset(content_type, body)
    try:
        return body.decode(charset, errors="replace")
    except LookupError:
        return body.decode("utf-8", errors="replace")


def pdf_text(body: bytes, max_pages: int = 300) -> tuple[str, str]:
    """Funkcja zwraca tekst i tytuł dokumentu PDF pobranego z sieci."""
    import pymupdf

    try:
        with pymupdf.open(stream=body, filetype="pdf") as document:
            title = (document.metadata or {}).get("title", "") or ""
            pages = [page.get_text("text") for page in list(document)[:max_pages]]
    except Exception as error:
        raise FetchError(f"Nie udało się odczytać pliku PDF: {error}") from error
    return normalize_text("\n\n".join(pages)), title.strip()

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
