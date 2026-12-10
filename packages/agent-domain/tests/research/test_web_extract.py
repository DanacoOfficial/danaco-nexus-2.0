# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/agent-domain/tests/research/test_web_extract.py
# Responsibility:   Implements test_web_extract.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-10
# License:          see the LICENSE file or https://www.danaco-group.pl

"""Wydobywanie treści stron HTML: główny tekst, metadane, odnośniki, kodowanie i PDF."""

from __future__ import annotations

import pymupdf
import pytest

from nexus_agent.research.web_extract import (
    MAX_LINKS,
    PageContent,
    decode_body,
    extract_html,
    normalize_text,
    pdf_text,
)
from nexus_agent.research.web_safety import FetchError

ARTICLE = " ".join(["Kraków przyciąga turystów zabytkami i kuchnią."] * 12)

PAGE = f"""<!doctype html>
<html lang="pl-PL">
<head>
  <title>  Przewodnik
     po Krakowie </title>
  <meta name="description" content="Najważniejsze   miejsca w mieście">
  <meta property="og:description" content="drugi opis jest pomijany">
  <meta property="og:site_name" content="Portal Podróży">
  <meta name="author" content="Anna Nowak">
  <meta property="article:published_time" content="2026-11-30">
  <link rel="canonical" href="/przewodnik">
</head>
<body>
  <nav><a href="/menu">Menu główne</a></nav>
  <div class="cookie-banner">Akceptujesz ciasteczka?</div>
  <div aria-hidden="true">ukryty tekst</div>
  <div role="navigation">nawigacja z rolą</div>
  <header><h1>Kraków w dwa dni</h1></header>
  <article>
    <h2>Dzień pierwszy</h2>
    <p>{ARTICLE}</p>
    <ul><li>Wawel</li><li>Rynek Główny</li></ul>
    <table><tr><th>Miejsce</th><td>Sukiennice</td></tr></table>
    <p>Więcej w <a href="https://example.org/wawel#bilety">przewodniku po Wawelu</a>.<br>Nowy wiersz</p>
    <p><a href="mailto:biuro@example.org">napisz</a> <a href="/rynek">Rynek</a> <a href="/rynek">Rynek drugi raz</a></p>
  </article>
  <footer>Stopka serwisu</footer>
  <script>alert("x")</script>
</body>
</html>"""


def test_extract_html_takes_article_metadata_and_links() -> None:
    result = extract_html(PAGE, "https://example.org/strona")
    assert result["title"] == "Przewodnik po Krakowie"
    assert result["description"] == "Najważniejsze miejsca w mieście"
    assert result["site_name"] == "Portal Podróży"
    assert result["author"] == "Anna Nowak"
    assert result["published"] == "2026-11-30"
    assert result["language"] == "pl-PL"
    assert result["canonical"] == "https://example.org/przewodnik"
    text = result["text"]
    assert text.startswith("## Dzień pierwszy")
    assert "- Wawel\n- Rynek Główny" in text
    assert "| Miejsce | Sukiennice" in text
    assert "Nowy wiersz" in text
    for hidden in (
        "Menu główne",
        "ciasteczka",
        "ukryty tekst",
        "nawigacja z rolą",
        "Stopka",
        "alert",
    ):
        assert hidden not in text
    assert result["links"] == [
        {"text": "przewodniku po Wawelu", "url": "https://example.org/wawel"},
        {"text": "Rynek", "url": "https://example.org/rynek"},
    ]


def test_extract_html_uses_whole_body_for_short_article_and_og_title() -> None:
    html = (
        "<html><head><meta property='og:title' content='Tytuł z OG'></head><body>"
        "<h3>Nagłówek</h3><article><p>Krótko.</p></article><p>Reszta strony</p></body></html>"
    )
    result = extract_html(html, "https://example.org/")
    assert result["title"] == "Tytuł z OG"
    assert result["text"] == "### Nagłówek\n\nKrótko.\n\nReszta strony"


def test_extract_html_survives_unclosed_tags_and_limits_links() -> None:
    links = "".join(
        f"<a href='https://example.org/{index}'>Odnośnik {index}</a>"
        for index in range(60)
    )
    html = f"<div class='sidebar'><p>pomocnicze<div><p>{links}</div></span><p>po bloku"
    result = extract_html(html, "https://example.org/")
    assert "pomocnicze" not in result["text"]
    assert len(result["links"]) <= MAX_LINKS
    unclosed = extract_html("<main><p>tekst bez końca", "https://example.org/")
    assert unclosed["text"] == "tekst bez końca"


def test_normalize_text_collapses_blank_lines_and_list_gaps() -> None:
    raw = "  Akapit   pierwszy \r\n\n\n\n- punkt 1\n\n- punkt 2\n\n#\n-\nKoniec  "
    assert normalize_text(raw) == "Akapit pierwszy\n\n- punkt 1\n- punkt 2\n\nKoniec"
    assert normalize_text("\n\n\n") == ""


@pytest.mark.parametrize(
    ("content_type", "body", "expected"),
    [
        ("text/html; charset=iso-8859-2", "Zażółć".encode("iso-8859-2"), "Zażółć"),
        (
            "text/html",
            b'<meta charset="windows-1250">' + "łódź".encode("cp1250"),
            "łódź",
        ),
        ("text/html; charset=nieznane-kodowanie", "żółw".encode(), "żółw"),
        ("text/plain", "bez nagłówka".encode(), "bez nagłówka"),
    ],
)
def test_decode_body_follows_header_meta_and_falls_back(
    content_type: str, body: bytes, expected: str
) -> None:
    assert expected in decode_body(body, content_type)


def test_pdf_text_reads_pages_and_title() -> None:
    document = pymupdf.open()
    for text in ("Strona pierwsza", "Strona druga"):
        page = document.new_page()
        page.insert_text((72, 72), text)
    document.set_metadata({"title": "  Raport  "})
    body = document.tobytes()
    document.close()
    text, title = pdf_text(body)
    assert title == "Raport"
    assert "Strona pierwsza" in text and "Strona druga" in text
    only_first, _title = pdf_text(body, max_pages=1)
    assert "Strona druga" not in only_first


def test_pdf_text_reports_damaged_file() -> None:
    with pytest.raises(FetchError, match="PDF"):
        pdf_text(b"to nie jest PDF")


def test_page_content_as_dict_contains_all_fields() -> None:
    page = PageContent(
        url="https://a.pl",
        final_url="https://a.pl/",
        status=200,
        content_type="text/html",
    )
    data = page.as_dict()
    assert (
        data["final_url"] == "https://a.pl/"
        and data["links"] == []
        and data["truncated"] is False
    )


# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
