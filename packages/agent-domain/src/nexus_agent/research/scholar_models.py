# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/agent-domain/src/nexus_agent/research/scholar_models.py
# Responsibility:   Implements scholar_models.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl

"""Model pracy naukowej i rozbiór odpowiedzi OpenAlex, Semantic Scholar, Crossref i arXiv."""

from __future__ import annotations

import re
import unicodedata
from dataclasses import asdict, dataclass, field
from typing import Any

# Odpowiedzi serwerów (WebDAV, CalDAV, arXiv) rozbiera defusedxml: odrzuca deklaracje encji
# i odwołania zewnętrzne (XXE, „billion laughs”), których ``xml.etree`` nie odrzuca.
from defusedxml import DefusedXmlException
from defusedxml import ElementTree as BezpieczneXML

OPENALEX = "https://api.openalex.org"


SEMANTIC_SCHOLAR = "https://api.semanticscholar.org/graph/v1"


#: Górny pułap odpowiedzi arXiv czytanej biblioteką standardową (httpx ma własne limity).
MAX_RESPONSE = 8 * 1024 * 1024


ARXIV = "https://export.arxiv.org/api/query"


CROSSREF = "https://api.crossref.org/works"


ATOM = "{http://www.w3.org/2005/Atom}"


ARXIV_NS = "{http://arxiv.org/schemas/atom}"


SOURCES = ("openalex", "semantic_scholar", "arxiv", "crossref")


# Semantic Scholar bez klucza ma wspólny limit zapytań – jedna ponowna próba po przerwie.
S2_RETRY_SECONDS = 1.5


S2_FIELDS = (
    "title,authors,year,venue,abstract,citationCount,externalIds,openAccessPdf,url,publicationDate"
)


S2_DETAIL_FIELDS = (
    S2_FIELDS
    + ",referenceCount,influentialCitationCount,tldr,fieldsOfStudy,publicationTypes,journal"
)


OPENALEX_SELECT = (
    "id,doi,display_name,publication_year,publication_date,authorships,primary_location,open_access,"
    "best_oa_location,cited_by_count,abstract_inverted_index,type"
)


# Stała mapuje dziedziny Semantic Scholar (fieldsOfStudy) na ich polskie nazwy.
FIELDS_OF_STUDY = {
    "informatyka": "Computer Science",
    "medycyna": "Medicine",
    "chemia": "Chemistry",
    "biologia": "Biology",
    "materiałoznawstwo": "Materials Science",
    "fizyka": "Physics",
    "geologia": "Geology",
    "psychologia": "Psychology",
    "sztuka": "Art",
    "historia": "History",
    "geografia": "Geography",
    "socjologia": "Sociology",
    "biznes": "Business",
    "zarządzanie": "Business",
    "nauki polityczne": "Political Science",
    "politologia": "Political Science",
    "ekonomia": "Economics",
    "filozofia": "Philosophy",
    "matematyka": "Mathematics",
    "inżynieria": "Engineering",
    "nauki o środowisku": "Environmental Science",
    "ochrona środowiska": "Environmental Science",
    "rolnictwo": "Agricultural and Food Sciences",
    "edukacja": "Education",
    "prawo": "Law",
    "językoznawstwo": "Linguistics",
    "lingwistyka": "Linguistics",
}


class ScholarError(Exception):
    """Wyjątek oznacza błąd bazy prac naukowych."""


@dataclass(slots=True)
class Paper:
    """Klasa opisuje pracę naukową w ujednoliconej postaci."""

    title: str
    authors: list[str] = field(default_factory=list)
    year: int | None = None
    venue: str = ""
    doi: str = ""
    abstract: str = ""
    citations: int | None = None
    url: str = ""
    pdf_url: str = ""
    open_access: bool = False
    published: str = ""
    ids: dict[str, str] = field(default_factory=dict)
    sources: list[str] = field(default_factory=list)
    rank: float = 0.0

    def as_dict(self, abstract_chars: int = 1500) -> dict[str, Any]:
        """Metoda zwraca słownik wyniku (skrócony abstrakt, cytowanie APA)."""
        data = asdict(self)
        data.pop("rank")
        if abstract_chars and len(self.abstract) > abstract_chars:
            data["abstract"] = self.abstract[:abstract_chars].rstrip() + "…"
        data["apa"] = apa_citation(self)
        return data


def clean_text(text: Any) -> str:
    return " ".join(str(text or "").split())


def strip_tags(text: str) -> str:
    return clean_text(re.sub(r"<[^>]+>", " ", text or ""))


def normalize_doi(value: str) -> str:
    """DOI bez prefiksu adresu, małymi literami."""
    value = (value or "").strip()
    value = re.sub(r"^(https?://)?(dx\.)?doi\.org/", "", value, flags=re.IGNORECASE)
    value = re.sub(r"^doi:\s*", "", value, flags=re.IGNORECASE)
    return value.lower()


def paper_title_key(title: str) -> str:
    folded = unicodedata.normalize("NFKD", title.lower())
    return re.sub(r"[^a-z0-9]+", "", folded)[:120]


def _author_apa(name: str) -> str:
    name = clean_text(name)
    if not name:
        return ""
    if "," in name:
        family, _, given = name.partition(",")
    else:
        parts = name.split(" ")
        if len(parts) == 1:
            return name
        family, given = parts[-1], " ".join(parts[:-1])
    initials = " ".join(f"{part[0]}." for part in re.split(r"[\s-]+", given.strip()) if part)
    return f"{family.strip()}, {initials}".strip().rstrip(",")


def apa_citation(paper: Paper) -> str:
    """Metoda zwraca cytowanie w stylu APA 7 (do listy źródeł raportu)."""
    authors = [_author_apa(name) for name in paper.authors if clean_text(name)]
    if len(authors) > 20:
        author_text = ", ".join(authors[:19]) + ", … " + authors[-1]
    elif len(authors) > 1:
        author_text = ", ".join(authors[:-1]) + ", & " + authors[-1]
    else:
        author_text = authors[0] if authors else ""
    year = f"({paper.year})" if paper.year else "(b.d.)"
    title = paper.title.rstrip(".")
    parts = [f"{author_text} {year}. {title}." if author_text else f"{title}. {year}."]
    if paper.venue:
        parts.append(f"*{paper.venue}*.")
    if paper.doi:
        parts.append(f"https://doi.org/{paper.doi}")
    elif paper.url:
        parts.append(paper.url)
    return " ".join(part for part in parts if part)


def _abstract_from_index(index: dict[str, list[int]] | None) -> str:
    if not index:
        return ""
    positions: dict[int, str] = {}
    for word, places in index.items():
        for place in places:
            positions[place] = word
    return " ".join(positions[key] for key in sorted(positions))


# Sekcja obejmuje Parsowanie odpowiedzi poszczególnych baz.


def parse_openalex(item: dict[str, Any]) -> Paper:
    """Praca z OpenAlex (``/works``)."""
    location = item.get("primary_location") or {}
    source = location.get("source") or {}
    best = item.get("best_oa_location") or {}
    open_access = item.get("open_access") or {}
    openalex_id = str(item.get("id") or "").rsplit("/", 1)[-1]
    return Paper(
        title=clean_text(item.get("display_name") or item.get("title")),
        authors=[
            clean_text((entry.get("author") or {}).get("display_name"))
            for entry in item.get("authorships") or []
            if (entry.get("author") or {}).get("display_name")
        ],
        year=item.get("publication_year"),
        venue=clean_text(source.get("display_name")),
        doi=normalize_doi(item.get("doi") or ""),
        abstract=_abstract_from_index(item.get("abstract_inverted_index")),
        citations=item.get("cited_by_count"),
        url=location.get("landing_page_url") or item.get("doi") or item.get("id") or "",
        pdf_url=best.get("pdf_url") or location.get("pdf_url") or "",
        open_access=bool(open_access.get("is_oa")),
        published=item.get("publication_date") or "",
        ids={"openalex": openalex_id} if openalex_id else {},
        sources=["openalex"],
    )


def parse_semantic_scholar(item: dict[str, Any]) -> Paper:
    """Praca z Semantic Scholar (Graph API)."""
    external = item.get("externalIds") or {}
    pdf = item.get("openAccessPdf") or {}
    ids = {"semantic_scholar": item.get("paperId", "")}
    if external.get("ArXiv"):
        ids["arxiv"] = external["ArXiv"]
    return Paper(
        title=clean_text(item.get("title")),
        authors=[
            clean_text(author.get("name"))
            for author in item.get("authors") or []
            if author.get("name")
        ],
        year=item.get("year"),
        venue=clean_text(item.get("venue") or (item.get("journal") or {}).get("name")),
        doi=normalize_doi(external.get("DOI") or ""),
        abstract=clean_text(item.get("abstract")),
        citations=item.get("citationCount"),
        url=item.get("url") or "",
        pdf_url=pdf.get("url") or "",
        open_access=bool(pdf.get("url")),
        published=item.get("publicationDate") or "",
        ids={key: value for key, value in ids.items() if value},
        sources=["semantic_scholar"],
    )


def parse_crossref(item: dict[str, Any]) -> Paper:
    """Praca z Crossref (``/works``)."""
    authors = []
    for author in item.get("author") or []:
        if author.get("family"):
            authors.append(clean_text(f"{author.get('given', '')} {author['family']}"))
        elif author.get("name"):
            authors.append(clean_text(author["name"]))
    date_parts = ((item.get("issued") or {}).get("date-parts") or [[None]])[0]
    year = date_parts[0] if date_parts and isinstance(date_parts[0], int) else None
    pdf = next(
        (
            link.get("URL", "")
            for link in item.get("link") or []
            if "pdf" in link.get("content-type", "")
        ),
        "",
    )
    title = item.get("title") or [""]
    venue = item.get("container-title") or [""]
    return Paper(
        title=clean_text(title[0] if title else ""),
        authors=authors,
        year=year,
        venue=clean_text(venue[0] if venue else ""),
        doi=normalize_doi(item.get("DOI") or ""),
        abstract=strip_tags(item.get("abstract") or ""),
        citations=item.get("is-referenced-by-count"),
        url=item.get("URL") or "",
        pdf_url=pdf,
        published="-".join(str(part) for part in date_parts if part) if year else "",
        sources=["crossref"],
    )


def parse_arxiv(xml_text: str) -> list[Paper]:
    """Prace z odpowiedzi Atom API arXiv."""
    try:
        root = BezpieczneXML.fromstring(xml_text)
    except (BezpieczneXML.ParseError, DefusedXmlException) as error:
        raise ScholarError(f"Nieprawidłowa odpowiedź arXiv: {error}") from error
    papers = []
    for entry in root.findall(f"{ATOM}entry"):
        entry_id = entry.findtext(f"{ATOM}id") or ""
        arxiv_id = re.sub(r"v\d+$", "", entry_id.rsplit("/abs/", 1)[-1])
        if not arxiv_id or "api/errors" in entry_id:
            continue
        published = entry.findtext(f"{ATOM}published") or ""
        pdf = next(
            (
                link.get("href", "")
                for link in entry.findall(f"{ATOM}link")
                if link.get("title") == "pdf" or link.get("type") == "application/pdf"
            ),
            f"https://arxiv.org/pdf/{arxiv_id}",
        )
        papers.append(
            Paper(
                title=clean_text(entry.findtext(f"{ATOM}title")),
                authors=[
                    clean_text(author.findtext(f"{ATOM}name"))
                    for author in entry.findall(f"{ATOM}author")
                ],
                year=int(published[:4]) if published[:4].isdigit() else None,
                venue=clean_text(entry.findtext(f"{ARXIV_NS}journal_ref")) or "arXiv",
                doi=normalize_doi(entry.findtext(f"{ARXIV_NS}doi") or f"10.48550/arXiv.{arxiv_id}"),
                abstract=clean_text(entry.findtext(f"{ATOM}summary")),
                url=f"https://arxiv.org/abs/{arxiv_id}",
                pdf_url=pdf,
                open_access=True,
                published=published[:10],
                ids={"arxiv": arxiv_id},
                sources=["arxiv"],
            )
        )
    return papers

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
