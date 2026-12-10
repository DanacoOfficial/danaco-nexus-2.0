# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/agent-domain/tests/research/test_scholar_models.py
# Responsibility:   Implements test_scholar_models.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-10
# License:          see the LICENSE file or https://www.danaco-group.pl

"""Rozbiór odpowiedzi OpenAlex, Semantic Scholar, Crossref i arXiv oraz cytowanie APA."""

from __future__ import annotations

import pytest

from nexus_agent.research.scholar_models import (
    Paper,
    ScholarError,
    apa_citation,
    normalize_doi,
    paper_title_key,
    parse_arxiv,
    parse_crossref,
    parse_openalex,
    parse_semantic_scholar,
    strip_tags,
)


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("https://doi.org/10.1000/ABC", "10.1000/abc"),
        ("http://dx.doi.org/10.1/x", "10.1/x"),
        ("doi: 10.5/Y", "10.5/y"),
        ("  ", ""),
    ],
)
def test_normalize_doi(raw: str, expected: str) -> None:
    assert normalize_doi(raw) == expected


def test_title_key_and_strip_tags() -> None:
    assert paper_title_key("Deep Learning: A Survey!") == "deeplearningasurvey"
    assert paper_title_key("Café Über") == "cafeuber"
    assert strip_tags("<jats:p>Wynik <b>ważny</b></jats:p>") == "Wynik ważny"


def test_apa_citation_formats_authors_year_venue_and_link() -> None:
    paper = Paper(
        title="Uczenie maszynowe w medycynie.",
        authors=["Jan Maria Kowalski", "Nowak, Anna", "Platon"],
        year=2024,
        venue="Medycyna Praktyczna",
        doi="10.1/abc",
    )
    assert apa_citation(paper) == (
        "Kowalski, J. M., Nowak, A., & Platon (2024). Uczenie maszynowe w medycynie. "
        "*Medycyna Praktyczna*. https://doi.org/10.1/abc"
    )
    alone = Paper(title="Bez autora", url="https://a.pl/praca")
    assert apa_citation(alone) == "Bez autora. (b.d.). https://a.pl/praca"
    many = Paper(
        title="Duży zespół",
        authors=[f"Autor N{index}" for index in range(25)],
        year=2020,
    )
    citation = apa_citation(many)
    assert ", … N24, A." in citation and "N19, A." not in citation


def test_as_dict_shortens_abstract_and_drops_rank() -> None:
    paper = Paper(title="Praca", abstract="słowo " * 400, rank=3.5)
    data = paper.as_dict(abstract_chars=100)
    assert "rank" not in data
    assert data["abstract"].endswith("…") and len(data["abstract"]) <= 101
    assert data["apa"].startswith("Praca.")
    assert paper.as_dict(abstract_chars=0)["abstract"] == paper.abstract


def test_parse_openalex() -> None:
    paper = parse_openalex(
        {
            "id": "https://openalex.org/W123",
            "doi": "https://doi.org/10.9/XYZ",
            "display_name": "  Sieci   neuronowe ",
            "publication_year": 2023,
            "publication_date": "2023-05-01",
            "authorships": [
                {"author": {"display_name": "Ewa Zielińska"}},
                {"author": {}},
            ],
            "primary_location": {
                "source": {"display_name": "Nature"},
                "landing_page_url": "https://nature.com/a",
            },
            "best_oa_location": {"pdf_url": "https://nature.com/a.pdf"},
            "open_access": {"is_oa": True},
            "cited_by_count": 42,
            "abstract_inverted_index": {"Sieci": [0], "uczą": [1], "się": [2]},
        }
    )
    assert paper.title == "Sieci neuronowe" and paper.authors == ["Ewa Zielińska"]
    assert paper.doi == "10.9/xyz" and paper.venue == "Nature"
    assert paper.abstract == "Sieci uczą się" and paper.citations == 42
    assert paper.pdf_url.endswith(".pdf") and paper.open_access is True
    assert paper.ids == {"openalex": "W123"} and paper.sources == ["openalex"]
    empty = parse_openalex({})
    assert empty.title == "" and empty.ids == {} and empty.abstract == ""


def test_parse_semantic_scholar() -> None:
    paper = parse_semantic_scholar(
        {
            "paperId": "abc",
            "title": "Transformery",
            "authors": [{"name": "Piotr Wiśniewski"}, {"name": ""}],
            "year": 2021,
            "journal": {"name": "Journal of AI"},
            "externalIds": {"DOI": "10.2/T", "ArXiv": "2101.00001"},
            "openAccessPdf": {"url": "https://x.org/t.pdf"},
            "citationCount": 7,
            "url": "https://semanticscholar.org/p/abc",
            "publicationDate": "2021-01-02",
        }
    )
    assert paper.venue == "Journal of AI" and paper.doi == "10.2/t"
    assert paper.ids == {"semantic_scholar": "abc", "arxiv": "2101.00001"}
    assert paper.open_access is True and paper.authors == ["Piotr Wiśniewski"]
    assert parse_semantic_scholar({"title": "x"}).ids == {}


def test_parse_crossref() -> None:
    paper = parse_crossref(
        {
            "title": ["Ekonomia energii"],
            "author": [
                {"given": "Adam", "family": "Lis"},
                {"name": "Konsorcjum Badawcze"},
                {},
            ],
            "issued": {"date-parts": [[2022, 3, 15]]},
            "container-title": ["Energy Policy"],
            "DOI": "10.3/EP",
            "abstract": "<jats:p>Analiza cen.</jats:p>",
            "is-referenced-by-count": 5,
            "URL": "https://doi.org/10.3/EP",
            "link": [
                {"URL": "https://x/a.html", "content-type": "text/html"},
                {"URL": "https://x/a.pdf", "content-type": "application/pdf"},
            ],
        }
    )
    assert paper.authors == ["Adam Lis", "Konsorcjum Badawcze"]
    assert paper.year == 2022 and paper.published == "2022-3-15"
    assert paper.abstract == "Analiza cen." and paper.pdf_url == "https://x/a.pdf"
    undated = parse_crossref({"title": [], "container-title": []})
    assert undated.year is None and undated.published == "" and undated.title == ""


ARXIV_FEED = """<?xml version="1.0" encoding="UTF-8"?>
<feed xmlns="http://www.w3.org/2005/Atom" xmlns:arxiv="http://arxiv.org/schemas/atom">
  <entry>
    <id>http://arxiv.org/abs/2401.01234v2</id>
    <published>2024-01-05T00:00:00Z</published>
    <title>Kwantowe
      obliczenia</title>
    <summary>  Krótki   opis. </summary>
    <author><name>Maria Skłodowska</name></author>
    <link href="http://arxiv.org/pdf/2401.01234v2" title="pdf" type="application/pdf"/>
    <arxiv:journal_ref>Phys. Rev. A 1</arxiv:journal_ref>
  </entry>
  <entry>
    <id>http://arxiv.org/abs/2402.00001v1</id>
    <published>bez-daty</published>
    <title>Druga</title>
  </entry>
  <entry>
    <id>http://arxiv.org/api/errors#incorrect_id</id>
    <title>Error</title>
  </entry>
</feed>"""


def test_parse_arxiv_reads_entries_and_skips_errors() -> None:
    papers = parse_arxiv(ARXIV_FEED)
    assert len(papers) == 2
    first, second = papers
    assert first.title == "Kwantowe obliczenia" and first.year == 2024
    assert first.venue == "Phys. Rev. A 1" and first.pdf_url.endswith("2401.01234v2")
    assert first.doi == "10.48550/arxiv.2401.01234"
    assert first.url == "https://arxiv.org/abs/2401.01234"
    assert second.year is None and second.venue == "arXiv"
    assert second.pdf_url == "https://arxiv.org/pdf/2402.00001"


def test_parse_arxiv_rejects_broken_and_entity_payloads() -> None:
    with pytest.raises(ScholarError):
        parse_arxiv("<feed><entry>")
    bomb = '<?xml version="1.0"?><!DOCTYPE l [<!ENTITY a "aaaa">]><feed>&a;</feed>'
    with pytest.raises(ScholarError):
        parse_arxiv(bomb)


# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
