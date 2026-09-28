"""Uwagi o witrynie przed publikacją: zasoby z cudzych serwerów, cudzy adres kanoniczny, ścieżki.

Wydzielone 28 września 2026 z narzędzi Web Kitu, kiedy zniknęły ``site_from_kit``
i ``site_from_template``. Kontrola nie robi pracy za model — mówi przy publikacji
(``site_publish``), co na stronie wysyła adres IP odwiedzającego do cudzych serwerów albo
wskazuje wyszukiwarce cudzy adres jako prawdziwy.
"""

from __future__ import annotations

import re
from pathlib import Path

from nexus.sciezki_programow import katalog_programu

MEDIA_Z_SIECI = re.compile(
    r"""<(?:script|img|source|iframe|video|audio)\b[^>]*\bsrc\s*=\s*["'](https?://[^"']+)""", re.I
)
LINK_Z_SIECI = re.compile(r"""<link\b([^>]*)>""", re.I)
LINK_HREF = re.compile(r"""\bhref\s*=\s*["'](https?://[^"']+)""", re.I)
LINK_REL = re.compile(r"""\brel\s*=\s*["']([^"']+)["']""", re.I)
#: Rodzaje odsyłaczy, które nie pobierają pliku ani nie łączą się z serwerem.
REL_BEZ_POBRANIA = frozenset({"canonical", "alternate", "me", "author", "license", "prev", "next"})


def _adresy_zasobow(tresc: str) -> list[str]:
    """Adresy, pod które przeglądarka naprawdę pójdzie, otwierając tę stronę."""
    wynik = list(MEDIA_Z_SIECI.findall(tresc))
    for atrybuty in LINK_Z_SIECI.findall(tresc):
        adres = LINK_HREF.search(atrybuty)
        if not adres:
            continue
        rel = LINK_REL.search(atrybuty)
        rodzaje = {r.lower() for r in rel.group(1).split()} if rel else set()
        if rodzaje & REL_BEZ_POBRANIA:
            continue
        wynik.append(adres.group(1))
    return wynik


#: Adres własny szablonu wpisany w metadane strony: ``<link rel="canonical">`` oraz
#: ``og:url``. To nie jest zasób do pobrania, tylko wskazanie „prawdziwy adres tej strony
#: jest gdzie indziej” — zostawione, mówi wyszukiwarce, że strona użytkownika jest kopią.
ADRES_KANONICZNY = re.compile(
    r"""<link\b[^>]*\brel\s*=\s*["']canonical["'][^>]*\bhref\s*=\s*["'](https?://[^"']+)"""
    r"""|<meta\b[^>]*\b(?:property|name)\s*=\s*["']og:url["'][^>]*\bcontent\s*=\s*["'](https?://[^"']+)""",
    re.I,
)

#: Adres od korzenia domeny w łańcuchu znaków skryptu — „/login”, „/panel/ustawienia”.
#: Wyłącznie do policzenia: przepisywać ścieżek w kodzie nie wolno, bo taki sam zapis bywa
#: kluczem albo zwykłym tekstem.
SCIEZKA_W_SKRYPCIE = re.compile(r"""["'`]/[a-z][a-z0-9/_-]{2,60}["'`]""")


def _uwagi_witryny(zrodlo: Path) -> list[str]:
    """Co w gotowej witrynie zaskoczy użytkownika po wstawieniu jej do szkicu."""
    z_sieci = 0
    serwery: dict[str, int] = {}
    for plik in zrodlo.rglob("*.html"):
        try:
            tresc = plik.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            continue
        for adres in _adresy_zasobow(tresc):
            z_sieci += 1
            serwer = adres.split("/", 3)[2] if adres.count("/") >= 2 else adres
            serwery[serwer] = serwery.get(serwer, 0) + 1
    uwagi: list[str] = []
    if z_sieci:
        # Sama liczba nie mówi, co pobrać. Nazwy serwerów mówią: z „fonts.googleapis.com”
        # bierze się kroje, z „cdn.jsdelivr.net” biblioteki — i wiadomo, czego szukać.
        najczestsze = sorted(serwery.items(), key=lambda pozycja: -pozycja[1])[:5]
        wykaz = ", ".join(f"{serwer} ({ile})" for serwer, ile in najczestsze)
        uwagi.append(
            f"Witryna ma {z_sieci} odwołań do zasobów z sieci (CDN): {wykaz}. Bez internetu "
            "część wyglądu nie wstanie, a odwiedzający łączy się z cudzym serwerem — pobierz "
            "te pliki do strony (site_import_file) i podmień odwołania na własne."
        )
        if any(serwer.endswith(("googleapis.com", "gstatic.com")) for serwer in serwery):
            # Kroje z Google to nie tylko wygląd: każde wejście na stronę wysyła adres IP
            # odwiedzającego do Google, a serwer ma te same rodziny u siebie.
            uwagi.append(
                "Kroje wczytują się z serwerów Google — każde wejście na stronę wysyła tam "
                "adres IP odwiedzającego, co przy stronie firmowej trzeba wpisać do "
                "informacji o przetwarzaniu. Przenieś je na serwer: te same rodziny leżą "
                f"w repozytorium krojów serwera ({katalog_programu('kroje')}, {katalog_programu('web')}): "
                "run_program z parametrem strona, podzbiór z polskimi znakami wycina pyftsubset "
                "wprost do strona/, tam też poprawiasz regułę @font-face i odwołania."
            )
    kanoniczne: dict[str, int] = {}
    for plik in zrodlo.rglob("*.html"):
        try:
            tresc = plik.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            continue
        for dopasowanie in ADRES_KANONICZNY.finditer(tresc):
            adres = dopasowanie.group(1) or dopasowanie.group(2)
            host = adres.split("/", 3)[2] if adres.count("/") >= 2 else adres
            kanoniczne[host] = kanoniczne.get(host, 0) + 1
    if kanoniczne:
        wykaz = ", ".join(f"{host} ({ile})" for host, ile in sorted(kanoniczne.items()))
        uwagi.append(
            f"Podstrony wskazują cudzy adres jako własny (canonical / og:url): {wykaz}. "
            "Zostawione mówi wyszukiwarce, że strona użytkownika jest kopią tamtej — trzeba "
            "podmienić te adresy na adres strony użytkownika albo je usunąć (site_write_file)."
        )
    w_skrypcie = 0
    for plik in zrodlo.rglob("*.js"):
        try:
            tresc = plik.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            continue
        w_skrypcie += len(SCIEZKA_W_SKRYPCIE.findall(tresc))
    if w_skrypcie:
        # Ścieżek w kodzie nie przepisujemy: w JavaScripcie „/panel” bywa adresem strony,
        # bywa kluczem, bywa fragmentem tekstu — automat pomyliłby je ze sobą.
        uwagi.append(
            f"W skryptach witryny jest {w_skrypcie} adresów liczonych od korzenia domeny "
            "(np. przekierowanie na „/login”). Ścieżek w kodzie nie przepisujemy — strona "
            "stoi pod „/s/<adres>/”, więc takie przejście trafi w pustkę. Sprawdź je zrzutem "
            "strony (run_program z parametrem strona, chrome --screenshot) i popraw ręcznie "
            "site_write_file."
        )
    return uwagi


uwagi_witryny = _uwagi_witryny
