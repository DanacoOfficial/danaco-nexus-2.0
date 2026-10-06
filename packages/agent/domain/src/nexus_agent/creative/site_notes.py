"""Uwagi o witrynie przed publikacją: zasoby z cudzych serwerów, cudzy adres kanoniczny, ścieżki.

Kontrola nie robi pracy za model — mówi przy publikacji
(``site_publish``), co na stronie wysyła adres IP odwiedzającego do cudzych serwerów albo
wskazuje wyszukiwarce cudzy adres jako prawdziwy.
"""

from __future__ import annotations

import re
from pathlib import Path

from nexus_agent.programs.paths import program_directory

MEDIA_FROM_NETWORK = re.compile(
    r"""<(?:script|img|source|iframe|video|audio)\b[^>]*\bsrc\s*=\s*["'](https?://[^"']+)""", re.I
)
LINK_FROM_NETWORK = re.compile(r"""<link\b([^>]*)>""", re.I)
LINK_HREF = re.compile(r"""\bhref\s*=\s*["'](https?://[^"']+)""", re.I)
LINK_REL = re.compile(r"""\brel\s*=\s*["']([^"']+)["']""", re.I)
#: Rodzaje odsyłaczy, które nie pobierają pliku ani nie łączą się z serwerem.
REL_WITHOUT_DOWNLOAD = frozenset({"canonical", "alternate", "me", "author", "license", "prev", "next"})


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


#: Adres własny szablonu wpisany w metadane strony: ``<link rel="canonical">`` oraz
#: ``og:url``. To nie jest zasób do pobrania, tylko wskazanie „prawdziwy adres tej strony
#: jest gdzie indziej” — zostawione, mówi wyszukiwarce, że strona użytkownika jest kopią.
CANONICAL_ADDRESS = re.compile(
    r"""<link\b[^>]*\brel\s*=\s*["']canonical["'][^>]*\bhref\s*=\s*["'](https?://[^"']+)"""
    r"""|<meta\b[^>]*\b(?:property|name)\s*=\s*["']og:url["'][^>]*\bcontent\s*=\s*["'](https?://[^"']+)""",
    re.I,
)

#: Adres od korzenia domeny w łańcuchu znaków skryptu — „/login”, „/panel/ustawienia”.
#: Wyłącznie do policzenia: przepisywać ścieżek w kodzie nie wolno, bo taki sam zapis bywa
#: kluczem albo zwykłym tekstem.
PATH_IN_SCRIPT = re.compile(r"""["'`]/[a-z][a-z0-9/_-]{2,60}["'`]""")


def _site_notes(source: Path) -> list[str]:
    """Co w gotowej witrynie zaskoczy użytkownika po wstawieniu jej do szkicu."""
    from_network = 0
    servers: dict[str, int] = {}
    for file in source.rglob("*.html"):
        try:
            content = file.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            continue
        for address in _resource_addresses(content):
            from_network += 1
            server = address.split("/", 3)[2] if address.count("/") >= 2 else address
            servers[server] = servers.get(server, 0) + 1
    notes: list[str] = []
    if from_network:
        # Sama liczba nie mówi, co pobrać. Nazwy serwerów mówią: z „fonts.googleapis.com”
        # bierze się kroje, z „cdn.jsdelivr.net” biblioteki — i wiadomo, czego szukać.
        most_common = sorted(servers.items(), key=lambda position: -position[1])[:5]
        list_ = ", ".join(f"{server} ({ile})" for server, ile in most_common)
        notes.append(
            f"Witryna ma {from_network} odwołań do zasobów z sieci (CDN): {list_}. Bez internetu "
            "część wyglądu nie wstanie, a odwiedzający łączy się z cudzym serwerem — pobierz "
            "te pliki do strony (site_import_file) i podmień odwołania na własne."
        )
        if any(server.endswith(("googleapis.com", "gstatic.com")) for server in servers):
            # Kroje z Google to nie tylko wygląd: każde wejście na stronę wysyła adres IP
            # odwiedzającego do Google, a serwer ma te same rodziny u siebie.
            notes.append(
                "Kroje wczytują się z serwerów Google — każde wejście na stronę wysyła tam "
                "adres IP odwiedzającego, co przy stronie firmowej trzeba wpisać do "
                "informacji o przetwarzaniu. Przenieś je na serwer: te same rodziny leżą "
                f"w repozytorium krojów serwera ({program_directory('kroje')}, {program_directory('web')}): "
                "run_program z parametrem strona, podzbiór z polskimi znakami wycina pyftsubset "
                "wprost do strona/, tam też poprawiasz regułę @font-face i odwołania."
            )
    canonical: dict[str, int] = {}
    for file in source.rglob("*.html"):
        try:
            content = file.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            continue
        for match in CANONICAL_ADDRESS.finditer(content):
            address = match.group(1) or match.group(2)
            host = address.split("/", 3)[2] if address.count("/") >= 2 else address
            canonical[host] = canonical.get(host, 0) + 1
    if canonical:
        list_ = ", ".join(f"{host} ({ile})" for host, ile in sorted(canonical.items()))
        notes.append(
            f"Podstrony wskazują cudzy adres jako własny (canonical / og:url): {list_}. "
            "Zostawione mówi wyszukiwarce, że strona użytkownika jest kopią tamtej — trzeba "
            "podmienić te adresy na adres strony użytkownika albo je usunąć (site_write_file)."
        )
    in_script = 0
    for file in source.rglob("*.js"):
        try:
            content = file.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            continue
        in_script += len(PATH_IN_SCRIPT.findall(content))
    if in_script:
        # Ścieżek w kodzie nie przepisujemy: w JavaScripcie „/panel” bywa adresem strony,
        # bywa kluczem, bywa fragmentem tekstu — automat pomyliłby je ze sobą.
        notes.append(
            f"W skryptach witryny jest {in_script} adresów liczonych od korzenia domeny "
            "(np. przekierowanie na „/login”). Ścieżek w kodzie nie przepisujemy — strona "
            "stoi pod „/s/<adres>/”, więc takie przejście trafi w pustkę. Sprawdź je zrzutem "
            "strony (run_program z parametrem strona, chrome --screenshot) i popraw ręcznie "
            "site_write_file."
        )
    return notes


site_notes = _site_notes
