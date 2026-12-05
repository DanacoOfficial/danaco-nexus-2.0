# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/agent-domain/src/nexus_agent/research/scholar.py
# Responsibility:   Implements scholar.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl

"""Wyszukiwanie prac naukowych w otwartych bazach bez kluczy API.

Źródła: OpenAlex, Semantic Scholar, arXiv i Crossref. Wyniki są scalane po DOI
(lub znormalizowanym tytule), a pola uzupełniane z kolejnych baz. Każda baza może
być chwilowo niedostępna (na przykład limit zapytań Semantic Scholar) – wtedy jej błąd
trafia do listy ``errors``, a pozostałe wyniki są zwracane normalnie.
"""

from __future__ import annotations

import math
import re
import time
import urllib.request
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from typing import Any
from urllib.parse import urlencode

import httpx

# Odpowiedzi serwerów (WebDAV, CalDAV, arXiv) rozbiera defusedxml: odrzuca deklaracje encji
# i odwołania zewnętrzne (XXE, „billion laughs”), których ``xml.etree`` nie odrzuca.
from nexus_agent.research.scholar_models import (
    ARXIV,
    CROSSREF,
    FIELDS_OF_STUDY,
    MAX_RESPONSE,
    OPENALEX,
    OPENALEX_SELECT,
    S2_FIELDS,
    S2_RETRY_SECONDS,
    SEMANTIC_SCHOLAR,
    SOURCES,
    Paper,
    ScholarError,
    paper_title_key,
    parse_arxiv,
    parse_crossref,
    parse_openalex,
    parse_semantic_scholar,
)
from nexus_agent.research.web_safety import USER_AGENT

# Sekcja obejmuje Zapytania.


@dataclass(slots=True)
class Query:
    """Klasa przechowuje parametry wyszukiwania prac."""

    text: str
    year_from: int | None = None
    year_to: int | None = None
    field: str = ""
    limit: int = 10
    contact_email: str = ""
    s2_api_key: str = ""

    @property
    def s2_field(self) -> str:
        """Funkcja zwraca dziedzinę w nazewnictwie Semantic Scholar (pustą, gdy nieznana)."""
        name = self.field.strip().lower()
        if not name:
            return ""
        if name in FIELDS_OF_STUDY:
            return FIELDS_OF_STUDY[name]
        english = {value.lower(): value for value in FIELDS_OF_STUDY.values()}
        return english.get(name, "")

    @property
    def text_with_field(self) -> str:
        """Zapytanie uzupełnione o dziedzinę, gdy baza nie filtruje dziedzin."""
        return (
            f"{self.text} {self.field}".strip() if self.field and not self.s2_field else self.text
        )


def _get(
    client: httpx.Client,
    url: str,
    params: dict[str, Any] | None = None,
    headers: dict[str, str] | None = None,
    retry_after_limit: float = 0,
) -> httpx.Response:
    try:
        response = client.get(url, params=params, headers=headers)
        if response.status_code == 429 and retry_after_limit:
            time.sleep(retry_after_limit)
            response = client.get(url, params=params, headers=headers)
    except httpx.HTTPError as error:
        raise ScholarError(f"brak połączenia ({error.__class__.__name__})") from error
    if response.status_code == 429:
        raise ScholarError("limit zapytań – spróbuj za chwilę")
    if response.status_code == 404:
        raise ScholarError("nie znaleziono")
    if response.status_code >= 400:
        raise ScholarError(f"błąd HTTP {response.status_code}")
    return response


def search_openalex(client: httpx.Client, query: Query) -> list[Paper]:
    """Funkcja wyszukuje w OpenAlex."""
    filters = []
    if query.year_from:
        filters.append(f"from_publication_date:{query.year_from}-01-01")
    if query.year_to:
        filters.append(f"to_publication_date:{query.year_to}-12-31")
    params: dict[str, Any] = {
        "search": query.text_with_field,
        "per-page": query.limit,
        "select": OPENALEX_SELECT,
    }
    if filters:
        params["filter"] = ",".join(filters)
    if query.contact_email:
        params["mailto"] = query.contact_email
    data = _get(client, f"{OPENALEX}/works", params).json()
    return [parse_openalex(item) for item in data.get("results", [])]


def _year_range(query: Query) -> str:
    if query.year_from and query.year_to:
        return f"{query.year_from}-{query.year_to}"
    if query.year_from:
        return f"{query.year_from}-"
    if query.year_to:
        return f"-{query.year_to}"
    return ""


def _s2_headers(api_key: str) -> dict[str, str] | None:
    return {"x-api-key": api_key} if api_key else None


def _arxiv_text(client: httpx.Client, params: dict[str, Any]) -> str:
    try:
        return _get(client, ARXIV, params).text
    except ScholarError as error:
        if "406" not in str(error):
            raise
    # Brama arXiv odrzuca kodem 406 część zapytań wyszukiwania wysłanych przez httpx (te same
    # zapytania z urllib i curl przechodzą) – zapasowo biblioteka standardowa.
    request = urllib.request.Request(
        f"{ARXIV}?{urlencode(params, safe=':[]')}", headers={"User-Agent": USER_AGENT}
    )
    try:
        with urllib.request.urlopen(request, timeout=25) as response:
            # Czytamy z zapasem jednego bajta ponad limit: gdy odpowiedź jest dłuższa,
            # wiadomo to od razu i nie wciągamy jej dalej do pamięci. Bez limitu obca
            # brama mogła oddać dowolnie duży dokument (odpowiedź arXiv dla setki prac
            # to ułamek megabajta).
            content = response.read(MAX_RESPONSE + 1)
    except OSError as error:
        raise ScholarError(f"błąd połączenia z arXiv ({error})") from error
    if len(content) > MAX_RESPONSE:
        raise ScholarError("odpowiedź arXiv przekroczyła dopuszczalny rozmiar")
    return content.decode("utf-8", errors="replace")


def search_semantic_scholar(client: httpx.Client, query: Query) -> list[Paper]:
    """Funkcja wyszukuje w Semantic Scholar (bez klucza obowiązuje wspólny limit zapytań)."""
    params: dict[str, Any] = {"query": query.text, "limit": query.limit, "fields": S2_FIELDS}
    if _year_range(query):
        params["year"] = _year_range(query)
    if query.s2_field:
        params["fieldsOfStudy"] = query.s2_field
    data = _get(
        client,
        f"{SEMANTIC_SCHOLAR}/paper/search",
        params,
        headers=_s2_headers(query.s2_api_key),
        retry_after_limit=S2_RETRY_SECONDS,
    ).json()
    return [parse_semantic_scholar(item) for item in data.get("data") or []]


def arxiv_query(query: Query) -> str:
    """Wyrażenie wyszukiwania arXiv (wszystkie słowa w dowolnym polu, opcjonalnie lata)."""
    words = [word for word in re.findall(r"[\w-]+", query.text_with_field) if len(word) > 1][:12]
    expression = " AND ".join(f"all:{word}" for word in words) or "all:*"
    if query.year_from or query.year_to:
        start = f"{query.year_from or 1991}01010000"
        end = f"{query.year_to or 2100}12312359"
        expression += f" AND submittedDate:[{start} TO {end}]"
    return expression


def search_arxiv(client: httpx.Client, query: Query) -> list[Paper]:
    """Funkcja wyszukuje w arXiv (preprinty: fizyka, matematyka, informatyka, biologia
    ilościowa…)."""
    params = {
        "search_query": arxiv_query(query),
        "start": 0,
        "max_results": query.limit,
        "sortBy": "relevance",
    }
    return parse_arxiv(_arxiv_text(client, params))


def search_crossref(client: httpx.Client, query: Query) -> list[Paper]:
    """Wyszukiwanie w Crossref (metadane publikacji z DOI)."""
    filters = []
    if query.year_from:
        filters.append(f"from-pub-date:{query.year_from}")
    if query.year_to:
        filters.append(f"until-pub-date:{query.year_to}")
    params: dict[str, Any] = {
        "query.bibliographic": query.text_with_field,
        "rows": query.limit,
        "select": (
            "DOI,title,author,issued,abstract,is-referenced-by-count,link,container-title,URL,type"
        ),
    }
    if filters:
        params["filter"] = ",".join(filters)
    if query.contact_email:
        params["mailto"] = query.contact_email
    data = _get(client, CROSSREF, params).json()
    return [
        parse_crossref(item)
        for item in (data.get("message") or {}).get("items", [])
        if item.get("title")
    ]


SEARCHERS: dict[str, Callable[[httpx.Client, Query], list[Paper]]] = {
    "openalex": search_openalex,
    "semantic_scholar": search_semantic_scholar,
    "arxiv": search_arxiv,
    "crossref": search_crossref,
}


def merge_papers(groups: dict[str, list[Paper]]) -> list[Paper]:
    """Scala wyniki baz (DOI lub tytuł), uzupełnia brakujące pola i porządkuje według trafności."""
    merged: dict[str, Paper] = {}
    for papers in groups.values():
        for position, paper in enumerate(papers):
            if not paper.title:
                continue
            key = f"doi:{paper.doi}" if paper.doi else f"t:{paper_title_key(paper.title)}"
            title_ref = f"t:{paper_title_key(paper.title)}"
            existing = merged.get(key) or merged.get(title_ref)
            score = 1.0 / (position + 1)
            if existing is None:
                paper.rank = score
                merged[key] = paper
                merged.setdefault(title_ref, paper)
                continue
            existing.rank += score
            for name in ("abstract", "venue", "url", "pdf_url", "published", "doi"):
                if not getattr(existing, name) and getattr(paper, name):
                    setattr(existing, name, getattr(paper, name))
            if not existing.authors:
                existing.authors = paper.authors
            existing.year = existing.year or paper.year
            if paper.citations is not None:
                existing.citations = max(existing.citations or 0, paper.citations)
            existing.open_access = existing.open_access or paper.open_access
            existing.ids.update({k: v for k, v in paper.ids.items() if k not in existing.ids})
            existing.sources.extend(
                source for source in paper.sources if source not in existing.sources
            )
            if existing.doi:
                merged.setdefault(f"doi:{existing.doi}", existing)
    unique = list({id(paper): paper for paper in merged.values()}.values())
    for paper in unique:
        paper.rank += 0.08 * math.log10((paper.citations or 0) + 1)
    return sorted(unique, key=lambda paper: paper.rank, reverse=True)


def scholar_client(timeout: float = 25) -> httpx.Client:
    """Klasa jest klientem HTTP dla baz prac naukowych."""
    return httpx.Client(
        timeout=httpx.Timeout(timeout, connect=10),
        headers={
            "User-Agent": USER_AGENT,
            "Accept": "application/json, application/atom+xml;q=0.9",
        },
        follow_redirects=True,
    )


def search(
    query: Query, sources: list[str] | None = None, client: httpx.Client | None = None
) -> dict[str, Any]:
    """Wyszukuje równolegle we wskazanych bazach; zwraca scalone wyniki i błędy baz."""
    chosen = [source for source in (sources or list(SOURCES)) if source in SEARCHERS]
    own_client = client is None
    client = client or scholar_client()
    groups: dict[str, list[Paper]] = {}
    errors: dict[str, str] = {}
    counts: dict[str, int] = {}
    try:
        with ThreadPoolExecutor(max_workers=len(chosen) or 1) as pool:
            futures = {source: pool.submit(SEARCHERS[source], client, query) for source in chosen}
            for source, future in futures.items():
                try:
                    groups[source] = future.result()
                    counts[source] = len(groups[source])
                except (ScholarError, ValueError, KeyError, TypeError) as error:
                    errors[source] = str(error) or error.__class__.__name__
    finally:
        if own_client:
            client.close()
    papers = merge_papers(groups)[: max(query.limit, 1) * 2]
    return {"papers": papers, "errors": errors, "counts": counts}

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
