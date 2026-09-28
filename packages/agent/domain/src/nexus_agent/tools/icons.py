"""Ikony Iconify dla projektów i stron: ponad 400 tys. znaków jako gotowy SVG.

Wydzielone 28 września 2026 z modułu narzędzi kodu i stron, którego pozostałe narzędzia
(kontrola kodu, audyt, zrzut i odchudzanie plików strony) zniknęły razem z gotowcami:
agent robi to sam programami serwera przez ``run_program``, z plikami strony w katalogu
roboczym. Ikony zostały, bo to katalog zasobów, a nie praca za model.
"""

from __future__ import annotations

import json
import os
import re
import shutil
from typing import Any

from PIL import Image
from pydantic import Field

from nexus.sciezki_programow import sciezka_programu
from nexus.tools.base import (
    ToolContext,
    ToolError,
    ToolInput,
    ToolResult,
    image_preview,
    registry,
)
from nexus.tworczy.strony import SiteError, check_path, site_store

IKONY_DIR = sciezka_programu("web", "ikony", nadpisanie=os.environ.get("NEXUS_IKONY_DIR"))
IKONY_INDEKS = IKONY_DIR / "indeks-nazw.tsv"
IKONY_JSON = IKONY_DIR / "iconify" / "node_modules" / "@iconify" / "json" / "json"
PODGLAD = 1280
BARWA = re.compile(r"^(#[0-9A-Fa-f]{3,8}|currentColor|[A-Za-z]{3,20})$")
NAZWA_IKONY = re.compile(r"^[a-z0-9][a-z0-9-]{0,39}:[a-z0-9][a-z0-9._-]{0,59}$")


# --- ikony ------------------------------------------------------------------------------------------

#: Zbiory o spójnym rysunku stawiamy wyżej w wynikach — inaczej wygrywają zbiory przypadkowe.
ZESTAWY_PIERWSZEGO_WYBORU = (
    "lucide",
    "tabler",
    "mdi",
    "ph",
    "material-symbols",
    "heroicons",
    "carbon",
    "bi",
    "solar",
    "fa6-solid",
)


def _dopasowane_ikony(zapytanie: str, zestaw: str, limit: int) -> list[str]:
    """Nazwy ikon (``zestaw:nazwa``) pasujące do wszystkich słów zapytania."""
    if not IKONY_INDEKS.is_file():
        raise ToolError("Zbiór ikon Iconify nie jest dostępny na tym serwerze.")
    slowa = [slowo for slowo in re.split(r"[^a-z0-9]+", zapytanie.lower()) if slowo]
    if not slowa:
        raise ToolError("Podaj, czego szukasz — np. „envelope”, „shopping cart”, „arrow right”.")
    prefiks = zestaw.strip().lower()
    trafienia: list[tuple[tuple[int, int, int], str]] = []
    with IKONY_INDEKS.open(encoding="utf-8", errors="replace") as plik:
        for wiersz in plik:
            pelna = wiersz.rstrip("\n")
            if not pelna:
                continue
            nazwa = pelna.split("\t", 1)[0]
            zbior, _, sama = nazwa.partition(":")
            if prefiks and zbior != prefiks:
                continue
            niskie = pelna.lower()
            if not all(slowo in niskie for slowo in slowa):
                continue
            haslo = "-".join(slowa)
            dokladnosc = 0 if sama == haslo else 1 if sama.startswith(haslo) else 2
            preferencja = (
                ZESTAWY_PIERWSZEGO_WYBORU.index(zbior)
                if zbior in ZESTAWY_PIERWSZEGO_WYBORU
                else len(ZESTAWY_PIERWSZEGO_WYBORU)
            )
            trafienia.append(((dokladnosc, preferencja, len(sama)), nazwa))
    trafienia.sort()
    return [nazwa for _, nazwa in trafienia[: limit * 4]]


def _zbior_ikon(zbior: str) -> dict[str, Any]:
    """Plik zbioru Iconify; nazwa jest sprawdzana, więc nie wychodzi poza katalog zbiorów."""
    if not re.fullmatch(r"[a-z0-9][a-z0-9-]{0,39}", zbior):
        raise ToolError(f"Niepoprawna nazwa zbioru ikon: {zbior!r}.")
    plik = IKONY_JSON / f"{zbior}.json"
    if not plik.is_file() or not plik.resolve().is_relative_to(IKONY_JSON.resolve()):
        raise ToolError(f"Zbiór ikon {zbior!r} nie jest dostępny na tym serwerze.")
    return json.loads(plik.read_text(encoding="utf-8"))


def _rysunek_ikony(dane: dict[str, Any], nazwa: str) -> tuple[str, int, int] | None:
    """Treść ikony i jej pole rysunku (z rozwinięciem odsyłaczy do ikony źródłowej)."""
    ikony = dane.get("icons", {})
    aliasy = dane.get("aliases", {})
    biezaca = nazwa
    for _ in range(5):
        if biezaca in ikony:
            ikona = ikony[biezaca]
            return (
                str(ikona.get("body", "")),
                int(ikona.get("width") or dane.get("width") or 24),
                int(ikona.get("height") or dane.get("height") or 24),
            )
        alias = aliasy.get(biezaca)
        if not alias:
            return None
        biezaca = str(alias.get("parent", ""))
    return None


def _svg_ikony(tresc: str, szerokosc: int, wysokosc: int, kolor: str, rozmiar: int) -> str:
    """Gotowy dokument SVG jednej ikony."""
    wymiar = f' width="{rozmiar}" height="{rozmiar}"' if rozmiar else ""
    styl = f' style="color:{kolor}"' if kolor != "currentColor" else ""
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {szerokosc} {wysokosc}"'
        f"{wymiar}{styl}>{tresc}</svg>"
    )


def _podglad_ikon(ctx: ToolContext, ikony: list[dict[str, Any]]) -> list[bytes]:
    """Pasek z wybranymi ikonami — żeby model zobaczył, co proponuje (gdy jest Inkscape)."""
    if not shutil.which("inkscape"):
        return []
    krok, bok = 96, 64
    czesci = []
    for numer, ikona in enumerate(ikony):
        skala = bok / max(ikona["szerokosc"], ikona["wysokosc"])
        czesci.append(
            f'<g transform="translate({numer * krok + 16},16) scale({skala:.4f})">{ikona["tresc"]}</g>'
        )
    arkusz = (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{len(ikony) * krok}" height="96" '
        f'viewBox="0 0 {len(ikony) * krok} 96"><rect width="100%" height="100%" fill="#ffffff"/>'
        f'<g color="#18181b">{"".join(czesci)}</g></svg>'
    )
    zrodlo = ctx.output_path("ikony-podglad.svg")
    zrodlo.write_text(arkusz, encoding="utf-8")
    cel = ctx.output_path("ikony-podglad.png")
    try:
        ctx.run_command(
            ["inkscape", str(zrodlo), "--export-type=png", f"--export-filename={cel}"], timeout=120
        )
    except ToolError:
        return []
    if not cel.is_file():
        return []
    with Image.open(cel) as obraz:
        return [image_preview(obraz, PODGLAD)]


class IkonyInput(ToolInput):
    zapytanie: str = Field(
        min_length=2,
        max_length=60,
        description="Czego szukasz — po angielsku, np. „envelope”, „shopping cart”, „arrow right”.",
    )
    zestaw: str = Field(
        default="",
        max_length=40,
        description="Ograniczenie do jednego zbioru, np. „lucide”, „mdi”, „tabler”, „material-symbols”.",
    )
    limit: int = Field(default=6, ge=1, le=20, description="Ile propozycji zwrócić.")
    kolor: str = Field(
        default="currentColor",
        max_length=40,
        description="Barwa ikony: „currentColor” (dziedziczy kolor tekstu), „#RRGGBB” albo nazwa barwy.",
    )
    rozmiar_px: int = Field(
        default=0, ge=0, le=512, description="Rozmiar w pikselach; 0 = bez wymiarów (ikona skaluje się)."
    )
    do_strony: str = Field(
        default="",
        max_length=64,
        description="Adres strony z modułu Strony: zapisz znalezione ikony jako pliki SVG w jej szkicu.",
    )
    katalog: str = Field(
        default="img/ikony", max_length=200, description="Katalog w szkicu strony dla zapisanych ikon."
    )


@registry.register(
    "icon_find",
    """Znajduje gotową ikonę i wstawia ją do projektu albo do strony.
Zbiór Iconify ma ponad 400 tys. znaków (Lucide, Material, Tabler, Phosphor, logotypy marek);
ikona wraca jako kod SVG, a na życzenie jako plik w szkicu strony. Stosuj, gdy w projekcie
graficznym albo na stronie potrzebny jest symbol: koperta, telefon, koszyk, strzałka, znak
serwisu. Kod SVG możesz wkleić wprost do treści strony albo do własnego rysunku SVG (render
Inkscape'em przez run_program), zamiast rysować symbol ręcznie. Zapytanie podawaj po angielsku.""",
    IkonyInput,
)
def icon_find(ctx: ToolContext, args: IkonyInput) -> ToolResult:
    if not BARWA.match(args.kolor):
        raise ToolError(f"Niedozwolona barwa ikony: {args.kolor!r}")
    nazwy = _dopasowane_ikony(args.zapytanie, args.zestaw, args.limit)
    if not nazwy:
        raise ToolError(f"Nie znalazłem ikony dla {args.zapytanie!r} — spróbuj innego słowa po angielsku.")
    zbiory: dict[str, dict[str, Any]] = {}
    znalezione: list[dict[str, Any]] = []
    for pelna in nazwy:
        ctx.check_cancelled()
        if len(znalezione) >= args.limit:
            break
        if not NAZWA_IKONY.fullmatch(pelna):
            continue
        zbior, _, nazwa = pelna.partition(":")
        if zbior not in zbiory:
            zbiory[zbior] = _zbior_ikon(zbior)
        rysunek = _rysunek_ikony(zbiory[zbior], nazwa)
        if rysunek is None:
            continue
        tresc, szerokosc, wysokosc = rysunek
        znalezione.append(
            {
                "nazwa": pelna,
                "tresc": tresc,
                "szerokosc": szerokosc,
                "wysokosc": wysokosc,
                "svg": _svg_ikony(tresc, szerokosc, wysokosc, args.kolor, args.rozmiar_px),
            }
        )
    if not znalezione:
        raise ToolError(f"Nie udało się odczytać ikon dla {args.zapytanie!r}.")

    zapisane: list[str] = []
    if args.do_strony:
        store = site_store(ctx.settings, ctx.owner_id)
        try:
            katalog = check_path(args.katalog, allow_empty=True)
            for ikona in znalezione:
                sciezka = f"{katalog}/{ikona['nazwa'].replace(':', '-')}.svg" if katalog else ""
                zapis = store.write_bytes(
                    args.do_strony,
                    sciezka or f"{ikona['nazwa'].replace(':', '-')}.svg",
                    ikona["svg"].encode("utf-8"),
                )
                zapisane.append(zapis["path"])
        except SiteError as blad:
            raise ToolError(str(blad)) from blad

    dane = {
        "ikony": [{"nazwa": poz["nazwa"], "svg": poz["svg"]} for poz in znalezione],
        "zapisane_pliki": zapisane,
    }
    podsumowanie = f"Ikony „{args.zapytanie}”: {len(znalezione)}"
    return ToolResult(
        dane,
        podsumowanie + (f", zapisane w stronie {args.do_strony}" if zapisane else ""),
        images=_podglad_ikon(ctx, znalezione),
    )


# --- odchudzanie plików strony ----------------------------------------------------------------------
