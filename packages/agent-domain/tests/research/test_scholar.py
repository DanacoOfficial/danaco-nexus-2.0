# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/agent-domain/tests/research/test_scholar.py
# Responsibility:   Implements test_scholar.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-10
# License:          see the LICENSE file or https://www.danaco-group.pl

"""Wyszukiwanie prac w czterech bazach na podstawionym transporcie HTTP, scalanie i błędy baz."""

from __future__ import annotations

import io
from collections.abc import Callable
from typing import Any, Self

import httpx
import pytest

from nexus_agent.research import scholar
from nexus_agent.research.scholar import Query, arxiv_query, merge_papers, search
from nexus_agent.research.scholar_models import MAX_RESPONSE, Paper, ScholarError

ARXIV_FEED = """<?xml version="1.0"?>
<feed xmlns="http://www.w3.org/2005/Atom">
  <entry>
    <id>http://arxiv.org/abs/2301.00002v1</id>
    <published>2023-01-01T00:00:00Z</published>
    <title>Graph neural networks</title>
    <author><name>Jan Nowak</name></author>
  </entry>
</feed>"""


def _openalex(_request: httpx.Request) -> httpx.Response:
    return httpx.Response(
        200,
        json={
            "results": [
                {
                    "display_name": "Graph Neural Networks",
                    "doi": "https://doi.org/10.1/gnn",
                    "publication_year": 2023,
                    "cited_by_count": 120,
                    "authorships": [{"author": {"display_name": "Jan Nowak"}}],
                },
                {"display_name": "Inny temat", "publication_year": 2020},
            ]
        },
    )


def _semantic(_request: httpx.Request) -> httpx.Response:
    return httpx.Response(
        200,
        json={
            "data": [
                {
                    "paperId": "s1",
                    "title": "Graph neural networks",
                    "externalIds": {"DOI": "10.1/GNN"},
                    "abstract": "Streszczenie z Semantic Scholar.",
                    "openAccessPdf": {"url": "https://s2/gnn.pdf"},
                    "citationCount": 150,
                }
            ]
        },
    )


def _crossref(_request: httpx.Request) -> httpx.Response:
    return httpx.Response(
        200,
        json={
            "message": {
                "items": [{"title": ["Crossref only"], "DOI": "10.9/c"}, {"DOI": "x"}]
            }
        },
    )


def _transport(
    handlers: dict[str, Callable[[httpx.Request], httpx.Response]],
    seen: list[httpx.Request],
) -> httpx.Client:
    def route(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        for host, handler in handlers.items():
            if request.url.host == host:
                return handler(request)
        return httpx.Response(500)

    return httpx.Client(transport=httpx.MockTransport(route))


def _all_sources() -> dict[str, Callable[[httpx.Request], httpx.Response]]:
    return {
        "api.openalex.org": _openalex,
        "api.semanticscholar.org": _semantic,
        "export.arxiv.org": lambda _request: httpx.Response(200, text=ARXIV_FEED),
        "api.crossref.org": _crossref,
    }


def test_search_merges_sources_by_doi_and_title() -> None:
    seen: list[httpx.Request] = []
    query = Query(
        "graph networks", year_from=2020, year_to=2024, limit=5, contact_email="a@b.pl"
    )
    with _transport(_all_sources(), seen) as client:
        result = search(query, client=client)
    papers: list[Paper] = result["papers"]
    assert result["errors"] == {}
    assert result["counts"] == {
        "openalex": 2,
        "semantic_scholar": 1,
        "arxiv": 1,
        "crossref": 1,
    }
    top = papers[0]
    assert top.doi == "10.1/gnn"
    assert set(top.sources) == {"openalex", "semantic_scholar", "arxiv"}
    assert top.abstract == "Streszczenie z Semantic Scholar." and top.citations == 150
    assert top.open_access is True and top.ids["semantic_scholar"] == "s1"
    titles = [paper.title for paper in papers]
    assert "Crossref only" in titles and "Inny temat" in titles
    openalex = next(
        request for request in seen if request.url.host == "api.openalex.org"
    )
    assert "from_publication_date:2020-01-01" in openalex.url.params["filter"]
    assert openalex.url.params["mailto"] == "a@b.pl"
    crossref = next(
        request for request in seen if request.url.host == "api.crossref.org"
    )
    assert crossref.url.params["filter"] == "from-pub-date:2020,until-pub-date:2024"


def test_search_reports_failing_source_and_keeps_others(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(scholar.time, "sleep", lambda _seconds: None)
    handlers = _all_sources()
    handlers["api.semanticscholar.org"] = lambda _request: httpx.Response(429)
    handlers["api.crossref.org"] = lambda _request: httpx.Response(503)
    handlers["api.openalex.org"] = lambda _request: httpx.Response(404)
    seen: list[httpx.Request] = []
    with _transport(handlers, seen) as client:
        result = search(
            Query("x"),
            sources=["openalex", "semantic_scholar", "crossref", "arxiv", "nieznana"],
            client=client,
        )
    assert result["errors"] == {
        "openalex": "nie znaleziono",
        "semantic_scholar": "limit zapytań – spróbuj za chwilę",
        "crossref": "błąd HTTP 503",
    }
    assert result["counts"] == {"arxiv": 1}
    assert (
        sum(1 for request in seen if request.url.host == "api.semanticscholar.org") == 2
    )


def test_connection_error_becomes_scholar_error() -> None:
    def broken(_request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("odmowa")

    with httpx.Client(transport=httpx.MockTransport(broken)) as client:
        with pytest.raises(ScholarError, match="ConnectError"):
            scholar.search_openalex(client, Query("x"))


def test_semantic_scholar_sends_field_year_and_key() -> None:
    seen: list[httpx.Request] = []
    handlers = {"api.semanticscholar.org": _semantic}
    with _transport(handlers, seen) as client:
        scholar.search_semantic_scholar(
            client, Query("białka", year_from=2019, field="biologia", s2_api_key="k")
        )
        scholar.search_semantic_scholar(client, Query("białka", year_to=2018))
    first, second = seen
    assert (
        first.url.params["fieldsOfStudy"] == "Biology"
        and first.url.params["year"] == "2019-"
    )
    assert first.headers["x-api-key"] == "k"
    assert second.url.params["year"] == "-2018" and "x-api-key" not in second.headers


def test_query_field_mapping_and_arxiv_expression() -> None:
    assert Query("x", field="Medicine").s2_field == "Medicine"
    assert Query("x", field="astrologia").s2_field == ""
    assert Query("sieci", field="astrologia").text_with_field == "sieci astrologia"
    assert Query("sieci", field="fizyka").text_with_field == "sieci"
    assert (
        arxiv_query(Query("a quantum-error code")) == "all:quantum-error AND all:code"
    )
    assert arxiv_query(Query("!")) == "all:*"
    ranged = arxiv_query(Query("spin", year_to=2010))
    assert ranged.endswith("submittedDate:[199101010000 TO 201012312359]")


class _Response(io.BytesIO):
    def __enter__(self) -> Self:
        return self

    def __exit__(self, *_args: object) -> None:
        self.close()


def test_arxiv_falls_back_to_urllib_after_406(monkeypatch: pytest.MonkeyPatch) -> None:
    requested: list[str] = []

    def urlopen(request: Any, timeout: float) -> _Response:
        requested.append(request.full_url)
        return _Response(ARXIV_FEED.encode())

    monkeypatch.setattr(scholar.urllib.request, "urlopen", urlopen)
    with _transport(
        {"export.arxiv.org": lambda _request: httpx.Response(406)}, []
    ) as client:
        papers = scholar.search_arxiv(client, Query("graph"))
    assert [paper.title for paper in papers] == ["Graph neural networks"]
    assert "search_query=all:graph" in requested[0]

    monkeypatch.setattr(
        scholar.urllib.request,
        "urlopen",
        lambda *_a, **_k: _Response(b"x" * (MAX_RESPONSE + 1)),
    )
    with _transport(
        {"export.arxiv.org": lambda _request: httpx.Response(406)}, []
    ) as client:
        with pytest.raises(ScholarError, match="rozmiar"):
            scholar.search_arxiv(client, Query("graph"))

    def offline(*_args: Any, **_kwargs: Any) -> _Response:
        raise OSError("sieć niedostępna")

    monkeypatch.setattr(scholar.urllib.request, "urlopen", offline)
    with _transport(
        {"export.arxiv.org": lambda _request: httpx.Response(406)}, []
    ) as client:
        with pytest.raises(ScholarError, match="arXiv"):
            scholar.search_arxiv(client, Query("graph"))
    with _transport(
        {"export.arxiv.org": lambda _request: httpx.Response(500)}, []
    ) as client:
        with pytest.raises(ScholarError, match="500"):
            scholar.search_arxiv(client, Query("graph"))


def test_merge_skips_untitled_and_ranks_by_position_and_citations() -> None:
    groups = {
        "a": [
            Paper(title=""),
            Paper(title="Pierwsza", citations=0),
            Paper(title="Druga", citations=10_000),
        ],
        "b": [
            Paper(
                title="pierwsza", doi="10.5/p", authors=["X Y"], year=2001, citations=3
            )
        ],
    }
    merged = merge_papers(groups)
    first = next(paper for paper in merged if paper.title == "Pierwsza")
    assert first.doi == "10.5/p" and first.authors == ["X Y"] and first.year == 2001
    assert first.citations == 3
    assert [paper.title for paper in merged] == ["Pierwsza", "Druga"]


def test_search_with_own_client_closes_it(monkeypatch: pytest.MonkeyPatch) -> None:
    closed: list[bool] = []

    class Client(httpx.Client):
        def close(self) -> None:
            closed.append(True)
            super().close()

    monkeypatch.setattr(
        scholar,
        "scholar_client",
        lambda: Client(transport=httpx.MockTransport(_crossref)),
    )
    result = search(Query("x"), sources=["crossref"])
    assert result["counts"] == {"crossref": 1} and closed == [True]


# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
