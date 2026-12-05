# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/agent-domain/src/nexus_agent/creative/site_checks.py
# Responsibility:   Implements site_checks.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl

"""Uwagi o witrynie przed publikacją: zasoby z cudzych serwerów, cudzy adres kanoniczny, ścieżki.

Kontrola nie robi pracy za model — mówi przy publikacji
(``site_publish``), co na stronie wysyła adres IP odwiedzającego do cudzych serwerów albo
wskazuje wyszukiwarce cudzy adres jako prawdziwy.
"""

from __future__ import annotations

import re
from collections.abc import Iterator
from pathlib import Path

from nexus_agent.programs.paths import program_directory

MEDIA_FROM_NETWORK = re.compile(
    r"""<(?:script|img|source|iframe|video|audio)\b[^>]*\bsrc\s*=\s*["'](https?://[^"']+)""", re.IGNORECASE
)
LINK_FROM_NETWORK = re.compile(r"""<link\b([^>]*)>""", re.IGNORECASE)
LINK_HREF = re.compile(r"""\bhref\s*=\s*["'](https?://[^"']+)""", re.IGNORECASE)
LINK_REL = re.compile(r"""\brel\s*=\s*["']([^"']+)["']""", re.IGNORECASE)
#: Rodzaje odsyłaczy, które nie pobierają pliku ani nie łączą się z serwerem.
REL_WITHOUT_DOWNLOAD = frozenset(
    {"canonical", "alternate", "me", "author", "license", "prev", "next"}
)


def _resource_addresses(content: str) -> list[str]:
    """Adresy, pod które przeglądarka naprawdę pójdzie, otwierając tę stronę."""
    result = list(MEDIA_FROM_NETWORK.findall(content))
    for attributes in LINK_FROM_NETWORK.findall(content):
        address = LINK_HREF.search(attributes)
        if not address:
            continue
        rel = LINK_REL.search(attributes)
        kinds = {r.lower() for r in rel.group(1).split()} if rel else set()
        if kinds & REL_WITHOUT_DOWNLOAD:
            continue
        result.append(address.group(1))
    return result


#: Wzorzec wykrywa adres własny szablonu wpisany w metadane strony: ``<link rel="canonical">`` oraz
#: ``og:url``. To nie jest zasób do pobrania, tylko wskazanie „prawdziwy adres tej strony
#: jest gdzie indziej” — zostawione, mówi wyszukiwarce, że strona użytkownika jest kopią.
CANONICAL_ADDRESS = re.compile(
    r"""<link\b[^>]*\brel\s*=\s*["']canonical["'][^>]*\bhref\s*=\s*["'](https?://[^"']+)"""
    r"""|<meta\b[^>]*\b(?:property|name)\s*=\s*["']og:url["'][^>]*\bcontent\s*=\s*["'](https?://[^"']+)""",
    re.IGNORECASE,
)

#: Wzorzec wykrywa adres od korzenia domeny w łańcuchu znaków skryptu — „/login”,
#: „/panel/ustawienia”.
#: Wyłącznie do policzenia: przepisywać ścieżek w kodzie nie wolno, bo taki sam zapis bywa
#: kluczem albo zwykłym tekstem.
PATH_IN_SCRIPT = re.compile(r"""["'`]/[a-z][a-z0-9/_-]{2,60}["'`]""")


def _texts(source: Path, pattern: str) -> Iterator[str]:
    """Treści plików witryny pasujących do wzorca; pliki nieczytelne są pomijane."""
    for file in source.rglob(pattern):
        try:
            yield file.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            continue


def _host(address: str) -> str:
    return address.split("/", 3)[2] if address.count("/") >= 2 else address


def _cdn_notes(source: Path) -> list[str]:
    """Wzorzec wykrywa odwołania do zasobów z sieci (CDN) i kroje wczytywane z serwerów Google."""
    from_network = 0
    servers: dict[str, int] = {}
    for content in _texts(source, "*.html"):
        for address in _resource_addresses(content):
            from_network += 1
            server = _host(address)
            servers[server] = servers.get(server, 0) + 1
    if not from_network:
        return []
    # Sama liczba nie mówi, co pobrać. Nazwy serwerów mówią: z „fonts.googleapis.com”
    # bierze się kroje, z „cdn.jsdelivr.net” biblioteki — i wiadomo, czego szukać.
    most_common = sorted(servers.items(), key=lambda position: -position[1])[:5]
    list_ = ", ".join(f"{server} ({count})" for server, count in most_common)
    notes = [
        (f"Witryna ma {from_network} odwołań do zasobów z sieci (CDN): {list_}. Bez internetu "
        "część wyglądu nie wstanie, a odwiedzający łączy się z cudzym serwerem — pobierz "
        "te pliki do strony (site_import_file) i podmień odwołania na własne.")
    ]
    if any(server.endswith(("googleapis.com", "gstatic.com")) for server in servers):
        # Kroje z Google to nie tylko wygląd: każde wejście na stronę wysyła adres IP
        # odwiedzającego do Google, a serwer ma te same rodziny u siebie.
        notes.append(
            "Kroje wczytują się z serwerów Google — każde wejście na stronę wysyła tam "
            "adres IP odwiedzającego, co przy stronie firmowej trzeba wpisać do "
            "informacji o przetwarzaniu. Przenieś je na serwer: te same rodziny leżą "
            f"w repozytorium krojów serwera ({program_directory('kroje')}, "
            f"{program_directory('web')}): "
            "run_program z parametrem strona, podzbiór z polskimi znakami wycina pyftsubset "
            "wprost do strona/, tam też poprawiasz regułę @font-face i odwołania."
        )
    return notes


def _canonical_notes(source: Path) -> list[str]:
    """Funkcja zwraca podstrony wskazujące cudzy adres jako własny (``canonical`` i ``og:url``)."""
    canonical: dict[str, int] = {}
    for content in _texts(source, "*.html"):
        for match in CANONICAL_ADDRESS.finditer(content):
            host = _host(match.group(1) or match.group(2))
            canonical[host] = canonical.get(host, 0) + 1
    if not canonical:
        return []
    list_ = ", ".join(f"{host} ({count})" for host, count in sorted(canonical.items()))
    return [
        (f"Podstrony wskazują cudzy adres jako własny (canonical / og:url): {list_}. "
        "Zostawione mówi wyszukiwarce, że strona użytkownika jest kopią tamtej — trzeba "
        "podmienić te adresy na adres strony użytkownika albo je usunąć (site_write_file).")
    ]


def _script_path_notes(source: Path) -> list[str]:
    """Adresy od korzenia domeny w skryptach — po wstawieniu witryny pod ``/s/<adres>/`` trafiają w
    pustkę."""
    in_script = sum(len(PATH_IN_SCRIPT.findall(content)) for content in _texts(source, "*.js"))
    if not in_script:
        return []
    # Ścieżek w kodzie nie przepisujemy: w JavaScripcie „/panel” bywa adresem strony,
    # bywa kluczem, bywa fragmentem tekstu — automat pomyliłby je ze sobą.
    return [
        (f"W skryptach witryny jest {in_script} adresów liczonych od korzenia domeny "
        "(np. przekierowanie na „/login”). Ścieżek w kodzie nie przepisujemy — strona "
        "stoi pod „/s/<adres>/”, więc takie przejście trafi w pustkę. Sprawdź je zrzutem "
        "strony (run_program z parametrem strona, chrome --screenshot) i popraw ręcznie "
        "site_write_file.")
    ]


def _site_checks(source: Path) -> list[str]:
    """Co w gotowej witrynie zaskoczy użytkownika po wstawieniu jej do szkicu."""
    return [*_cdn_notes(source), *_canonical_notes(source), *_script_path_notes(source)]


site_checks = _site_checks

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
