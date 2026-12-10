# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/agent-domain/tests/research/test_scholar_details.py
# Responsibility:   Implements test_scholar_details.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-10
# License:          see the LICENSE file or https://www.danaco-group.pl

"""Szczegóły pracy: rozpoznanie identyfikatora, zestawienie OpenAlex, Semantic Scholar i arXiv."""

from __future__ import annotations

import httpx
import pytest

from nexus_agent.research import scholar_details
from nexus_agent.research.scholar_details import classify_identifier, paper_details
from nexus_agent.research.scholar_models import ScholarError

ARXIV_ENTRY = """<?xml version="1.0"?>
<feed xmlns="http://www.w3.org/2005/Atom">
  <entry>
    <id>http://arxiv.org/abs/2105.01234v3</id>
    <published>2021-05-04T00:00:00Z</published>
    <title>Attention models</title>
    <summary>Streszczenie z arXiv.</summary>
  </entry>
</feed>"""


@pytest.mark.parametrize(
    ("identifier", "expected"),
    [
        ("https://arxiv.org/abs/2105.01234v3", ("arxiv", "2105.01234")),
        ("https://arxiv.org/pdf/2105.01234.pdf", ("arxiv", "2105.01234")),
        ("arXiv:2105.01234v2", ("arxiv", "2105.01234")),
        ("https://doi.org/10.1038/NATURE14539", ("doi", "10.1038/nature14539")),
        ("https://openalex.org/w2741809807", ("openalex", "W2741809807")),
        ("A" * 40, ("semantic_scholar", "a" * 40)),
        ("  Deep learning  ", ("title", "Deep learning")),
    ],
)
def test_classify_identifier(identifier: str, expected: tuple[str, str]) -> None:
    assert classify_identifier(identifier) == expected


def _client(routes: dict[str, httpx.Response], seen: list[str]) -> httpx.Client:
    def handle(request: httpx.Request) -> httpx.Response:
        seen.append(f"{request.url.host}{request.url.raw_path.decode()}")
        for prefix, response in routes.items():
            if f"{request.url.host}{request.url.path}".startswith(prefix):
                return response
        return httpx.Response(404)

    return httpx.Client(transport=httpx.MockTransport(handle))


OPENALEX_WORK = {
    "id": "https://openalex.org/W1",
    "doi": "https://doi.org/10.48550/arxiv.2105.01234",
    "display_name": "Attention Models",
    "publication_year": 2021,
    "primary_topic": {"display_name": "Uczenie maszynowe"},
    "keywords": [{"display_name": "attention"}, {"display_name": None}],
    "type": "preprint",
}

S2_PAPER = {
    "paperId": "p1",
    "title": "Attention models",
    "externalIds": {"DOI": "10.48550/arXiv.2105.01234", "ArXiv": "2105.01234"},
    "referenceCount": 31,
    "influentialCitationCount": 4,
    "tldr": {"text": "Krótko o uwadze."},
    "fieldsOfStudy": ["Computer Science"],
    "publicationTypes": None,
}


def test_paper_details_for_arxiv_combines_three_sources() -> None:
    seen: list[str] = []
    routes = {
        "api.openalex.org/works/": httpx.Response(200, json=OPENALEX_WORK),
        "api.semanticscholar.org/graph/v1/paper/": httpx.Response(200, json=S2_PAPER),
        "export.arxiv.org/api/query": httpx.Response(200, text=ARXIV_ENTRY),
    }
    with _client(routes, seen) as client:
        paper = paper_details("arXiv:2105.01234", client=client, contact_email="a@b.pl")
    assert paper["title"] == "Attention Models"
    assert set(paper["sources"]) == {"openalex", "semantic_scholar", "arxiv"}
    assert paper["topic"] == "Uczenie maszynowe" and paper["keywords"] == ["attention"]
    assert paper["references_count"] == 31 and paper["tldr"] == "Krótko o uwadze."
    assert "publication_types" not in paper
    assert paper["abstract"] == "Streszczenie z arXiv." and paper["errors"] == {}
    assert any("doi:10.48550/arXiv.2105.01234" in url for url in seen)
    assert any("ARXIV:2105.01234" in url for url in seen)


def test_paper_details_by_title_resolves_through_search_and_reports_errors() -> None:
    seen: list[str] = []
    routes = {
        "api.openalex.org/works/doi:": httpx.Response(503),
        "api.openalex.org/works": httpx.Response(
            200, json={"results": [OPENALEX_WORK]}
        ),
        "api.crossref.org/works": httpx.Response(200, json={"message": {"items": []}}),
        "api.semanticscholar.org/graph/v1/paper/": httpx.Response(200, json=S2_PAPER),
    }
    with _client(routes, seen) as client:
        paper = paper_details("Attention models", client=client)
    assert paper["errors"] == {"openalex": "błąd HTTP 503"}
    assert paper["sources"] == ["semantic_scholar"]


def test_paper_details_raises_when_nothing_found(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    with _client({}, []) as client:
        with pytest.raises(ScholarError, match="openalex: nie znaleziono"):
            paper_details("10.1234/brak", client=client)
    empty = {
        "api.openalex.org/works": httpx.Response(200, json={"results": []}),
        "api.crossref.org": httpx.Response(200, json={}),
    }
    with _client(empty, []) as client:
        with pytest.raises(ScholarError, match="tytule"):
            paper_details("Nieistniejący tytuł pracy", client=client)

    closed: list[bool] = []

    class Client(httpx.Client):
        def close(self) -> None:
            closed.append(True)
            super().close()

    routes = {"api.semanticscholar.org": httpx.Response(200, json=S2_PAPER)}
    monkeypatch.setattr(
        scholar_details,
        "scholar_client",
        lambda: Client(
            transport=httpx.MockTransport(lambda _r: routes["api.semanticscholar.org"])
        ),
    )
    paper = paper_details("a" * 40)
    assert paper["title"] == "Attention models" and closed == [True]


# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
