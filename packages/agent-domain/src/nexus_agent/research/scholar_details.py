# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/agent-domain/src/nexus_agent/research/scholar_details.py
# Responsibility:   Implements scholar_details.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl

"""Szczegóły jednej pracy naukowej: rozpoznanie identyfikatora i zestawienie danych z
kilku źródeł."""

from __future__ import annotations

import re
from collections.abc import Callable
from typing import Any
from urllib.parse import quote

import httpx

# --- Zapytania ------------------------------------------------------------------------------
from nexus_agent.research.scholar import (
    Query,
    _arxiv_text,
    _get,
    _s2_headers,
    merge_papers,
    scholar_client,
    search,
)

# Odpowiedzi serwerów (WebDAV, CalDAV, arXiv) rozbiera defusedxml: odrzuca deklaracje encji
# i odwołania zewnętrzne (XXE, „billion laughs”), których ``xml.etree`` nie odrzuca.
from nexus_agent.research.scholar_models import (
    OPENALEX,
    S2_DETAIL_FIELDS,
    S2_RETRY_SECONDS,
    SEMANTIC_SCHOLAR,
    Paper,
    ScholarError,
    normalize_doi,
    parse_arxiv,
    parse_openalex,
    parse_semantic_scholar,
)


def classify_identifier(identifier: str) -> tuple[str, str]:
    """Rodzaj identyfikatora pracy: doi, arxiv, openalex, semantic_scholar albo title."""
    value = identifier.strip()
    arxiv = re.search(
        r"arxiv\.org/(?:abs|pdf)/([\w.-]+?)(?:v\d+)?(?:\.pdf)?$", value, re.IGNORECASE
    )
    if arxiv:
        return "arxiv", arxiv.group(1)
    if re.fullmatch(r"(arxiv:)?\d{4}\.\d{4,5}(v\d+)?", value, re.IGNORECASE):
        return "arxiv", re.sub(r"(?i)^arxiv:|v\d+$", "", value)
    doi = normalize_doi(value)
    if re.match(r"^10\.\d{4,9}/\S+$", doi):
        return "doi", doi
    openalex = re.fullmatch(r"(?:https?://openalex\.org/)?(W\d+)", value, re.IGNORECASE)
    if openalex:
        return "openalex", openalex.group(1).upper()
    if re.fullmatch(r"[0-9a-f]{40}", value.lower()):
        return "semantic_scholar", value.lower()
    return "title", value


def _resolve_title(value: str, client: httpx.Client, contact_email: str) -> tuple[str, str]:
    """Rodzaj i wartość identyfikatora najlepszej pracy znalezionej po tytule."""
    found = search(
        Query(value, limit=3, contact_email=contact_email), ["openalex", "crossref"], client
    )
    if not found["papers"]:
        raise ScholarError("Nie znaleziono pracy o podanym tytule.")
    best = found["papers"][0]
    return ("doi", best.doi) if best.doi else ("openalex", best.ids.get("openalex", ""))


def _openalex_details(
    client: httpx.Client, kind: str, value: str, params: dict[str, str] | None
) -> tuple[list[Paper], dict[str, Any]]:
    path = {"doi": f"doi:{value}", "openalex": value, "arxiv": f"doi:10.48550/arXiv.{value}"}[kind]
    item = _get(client, f"{OPENALEX}/works/{quote(path, safe=':/')}", params).json()
    topic = (item.get("primary_topic") or {}).get("display_name")
    keywords = [entry.get("display_name") for entry in item.get("keywords") or []]
    extra = {
        "topic": topic or "",
        "keywords": [k for k in keywords if k][:10],
        "type": item.get("type", ""),
    }
    return [parse_openalex(item)], extra


def _semantic_scholar_details(
    client: httpx.Client, s2_id: str, s2_api_key: str
) -> tuple[list[Paper], dict[str, Any]]:
    item = _get(
        client,
        f"{SEMANTIC_SCHOLAR}/paper/{quote(s2_id, safe=':/')}",
        {"fields": S2_DETAIL_FIELDS},
        headers=_s2_headers(s2_api_key),
        retry_after_limit=S2_RETRY_SECONDS,
    ).json()
    extra = {
        "references_count": item.get("referenceCount"),
        "influential_citations": item.get("influentialCitationCount"),
        "tldr": (item.get("tldr") or {}).get("text", ""),
        "fields_of_study": item.get("fieldsOfStudy") or [],
        "publication_types": item.get("publicationTypes") or [],
    }
    return [parse_semantic_scholar(item)], extra


def _collect_details(
    client: httpx.Client, kind: str, value: str, contact_email: str, s2_api_key: str
) -> tuple[dict[str, list[Paper]], dict[str, Any], dict[str, str]]:
    """Dane pracy z kolejnych źródeł: prace według źródła, dodatkowe pola i błędy źródeł."""
    groups: dict[str, list[Paper]] = {}
    extra: dict[str, Any] = {}
    errors: dict[str, str] = {}
    params = {"mailto": contact_email} if contact_email else None
    if kind == "title":
        kind, value = _resolve_title(value, client, contact_email)
    s2_id = {"doi": f"DOI:{value}", "arxiv": f"ARXIV:{value}", "semantic_scholar": value}.get(kind)
    steps: list[tuple[str, Callable[[], tuple[list[Paper], dict[str, Any]]]]] = []
    if kind in ("doi", "openalex", "arxiv"):
        steps.append(("openalex", lambda: _openalex_details(client, kind, value, params)))
    if s2_id:
        steps.append(
            ("semantic_scholar", lambda: _semantic_scholar_details(client, s2_id, s2_api_key))
        )
    if kind == "arxiv":
        steps.append(("arxiv", lambda: (parse_arxiv(_arxiv_text(client, {"id_list": value})), {})))
    for source, step in steps:
        try:
            papers, more = step()
        except ScholarError as error:
            errors[source] = str(error)
            continue
        if papers:
            groups[source] = papers
        extra.update(more)
    return groups, extra, errors


def paper_details(
    identifier: str,
    client: httpx.Client | None = None,
    contact_email: str = "",
    s2_api_key: str = "",
) -> dict[str, Any]:
    """Szczegóły pracy (OpenAlex + Semantic Scholar, dla arXiv także arXiv)."""
    kind, value = classify_identifier(identifier)
    own_client = client is None
    client = client or scholar_client()
    try:
        groups, extra, errors = _collect_details(client, kind, value, contact_email, s2_api_key)
    finally:
        if own_client:
            client.close()
    merged = merge_papers(groups)
    if not merged:
        raise ScholarError(
            "Nie udało się pobrać danych pracy: "
            + "; ".join(f"{k}: {v}" for k, v in errors.items())
        )
    paper = merged[0].as_dict(abstract_chars=0)
    paper.update({key: value for key, value in extra.items() if value not in (None, "", [])})
    paper["errors"] = errors
    return paper

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
