"""Biblioteki materiałów serwera w instrukcji agenta: szablony, bloki, ikony, kroje, style, 3D, ruch.

Właściciel ustalił 28 września 2026, że biblioteki dostępne dla modelu mają iść w setki i tysiące
(szablony, ikony, kroje, style, efekty 3D, przejścia), a zarazem nie mogą być modelowi narzucane:
model sam wybiera najlepsze. Moduł składa przy każdym zadaniu spis bibliotek z ich wielkością,
miejscem na dysku i sposobem przeszukania. Niczego nie wybiera za model i nie ustala kolejności
„najpierw to, potem tamto” — liczby biorą się z dysku, więc nowa paczka jest w spisie od razu.
"""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

from nexus.sciezki_programow import katalog_programu

PROGRAMY = Path(os.environ.get("NEXUS_PROGRAMY_SERWERA", "/danaco/programy"))


def _json(sciezka: Path) -> dict[str, Any]:
    try:
        dane = json.loads(sciezka.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return dane if isinstance(dane, dict) else {}


def _katalogi(sciezka: Path) -> list[Path]:
    """Podkatalogi bez ukrytych i pomocniczych (``_tools``)."""
    if not sciezka.is_dir():
        return []
    return [p for p in sorted(sciezka.iterdir()) if p.is_dir() and not p.name.startswith((".", "_"))]


def _liczba(wartosc: int) -> str:
    """Liczba z odstępem tysięcy, jak w polskim tekście (412 503)."""
    return f"{wartosc:,}".replace(",", " ")


def _pozycje(manifest: dict[str, Any]) -> int:
    pozycje = manifest.get("pozycje")
    return len(pozycje) if isinstance(pozycje, list) else 0


def wykaz_bibliotek(korzen: Path | None = None) -> str:
    """Spis bibliotek do instrukcji agenta; pusty, gdy serwer nie ma żadnej z nich."""
    k = korzen or PROGRAMY
    web = katalog_programu("web", k)
    wiersze: list[str] = []

    kolekcja = web / "kolekcja"
    szablony = [p for p in _katalogi(kolekcja / "szablony") if (p / "meta.json").is_file()]
    if szablony:
        gotowe = sum(1 for p in szablony if (p / "witryna").is_dir())
        bloki = len(_katalogi(kolekcja / "bloki"))
        wiersze.append(
            f"- **Szablony stron i aplikacji** — projekty otwarte: {_liczba(len(szablony))} (z gotową, "
            f"zbudowaną witryną: {gotowe}, reszta ze źródłami do zbudowania), biblioteki bloków: {bloki}; "
            f"`{kolekcja / 'szablony'}`, `{kolekcja / 'bloki'}`. Opis każdego "
            "(licencja, stos, charakter, liczba stron) jest w jego `meta.json`; szukasz site_kit_catalog "
            "(pole `szukaj_szablonu`) albo `jq` przez run_program."
        )

    kit = web / "kit"
    if kit.is_dir():
        sekcje = sum(1 for _ in (kit / "sections").rglob("*.astro")) if (kit / "sections").is_dir() else 0
        wiersze.append(
            f"- **Danaco Web Kit** — presety branżowe: {len(_katalogi(kit / 'presets'))}, motywy: "
            f"{len(_katalogi(kit / 'themes'))}, sekcje: {sekcje}, szablony aplikacji; `{kit}` "
            "(site_kit_catalog, app_templates)."
        )

    ikony = web / "ikony"
    if ikony.is_dir():
        zestawy = ikony / "iconify" / "node_modules" / "@iconify" / "json" / "json"
        liczba_zestawow = sum(1 for _ in zestawy.glob("*.json")) if zestawy.is_dir() else 0
        indeks = ikony / "indeks-nazw.tsv"
        try:
            znakow = sum(1 for _ in indeks.open(encoding="utf-8")) if indeks.is_file() else 0
        except OSError:
            znakow = 0
        inne = [p.name for p in _katalogi(ikony) if p.name != "iconify"]
        wiersze.append(
            f"- **Ikony** — zestawy Iconify: {liczba_zestawow} (znaków: {_liczba(znakow)}), kolekcje spoza "
            f"Iconify: {len(inne)} (ikony 3D, animowane, emoji, logotypy, znaki płatności, architektura "
            f"chmury); `{ikony}` (icon_find)."
        )

    kroje_web = web / "kroje"
    kroje = katalog_programu("kroje", k)
    if kroje_web.is_dir() or kroje.is_dir():
        google = sum(len(_katalogi(kroje_web / "google" / licencja)) for licencja in ("ofl", "apache", "ufl"))
        odlewnie = [p for p in _katalogi(kroje_web) if p.name != "google"]
        projektowe = _json(kroje / "manifest.json").get("podsumowanie") or {}
        wiersze.append(
            f"- **Kroje pisma** — do stron: rodziny Google Fonts: {_liczba(google)}, odlewnie niezależne: "
            f"{len(odlewnie)} (`{kroje_web}`); do projektów graficznych rodziny: "
            f"{projektowe.get('rodzin', 0)} (`{kroje}`, `manifest.json`; fontconfig widzi je same)."
        )

    web_biblioteki = katalog_programu("web-biblioteki", k)
    npm = _json(web_biblioteki / "manifest.json")
    if npm:
        kategorie = (npm.get("podsumowanie") or {}).get("wedlug_kategorii") or {}
        najwieksze = ", ".join(
            f"{nazwa} {liczba}" for nazwa, liczba in sorted(kategorie.items(), key=lambda kv: -kv[1])[:8]
        )
        wiersze.append(
            f"- **Biblioteki npm do stron i aplikacji** — pakiety offline: {_pozycje(npm)} "
            f"(style i komponenty UI, animacje, 3D, wykresy, mapy, edytory…; najliczniejsze: {najwieksze}): "
            f"`{web_biblioteki}`, opis w `manifest.json`, pakiety z magazynu pnpm bez sieci "
            "(`danaco-web-katalog`)."
        )

    katalog_grafiki = katalog_programu("grafika", k)
    grafika = _json(katalog_grafiki / "manifest.json")
    if grafika:
        wiersze.append(
            f"- **Grafika** — kolekcje: {grafika.get('liczba_pozycji') or _pozycje(grafika)}, pliki: "
            f"{_liczba(int(grafika.get('suma_plikow') or 0))} — ilustracje, awatary, wzory i tła, "
            f"palety i gradienty, tekstury, makiety urządzeń: `{katalog_grafiki}` (asset_library)."
        )

    katalog_ruchu = katalog_programu("ruch", k)
    ruch = _json(katalog_ruchu / "manifest.json")
    lottie = _json(web / "lottie" / "indeks.json")
    if ruch or lottie:
        podsumowanie = ruch.get("podsumowanie") or {}
        wiersze.append(
            f"- **Ruch i efekty** — paczki: {podsumowanie.get('pozycji', _pozycje(ruch))}, pliki: "
            f"{_liczba(int(podsumowanie.get('plikow') or 0))} — animowane tła WebGL i canvas, shadery GLSL, "
            f"biblioteki animacji CSS i JS, krzywe i efekty (`{katalog_ruchu}`); animacje Lottie: "
            f"{_liczba(int(lottie.get('pozycji') or 0))} (`{web / 'lottie'}`)."
        )

    katalog_mediow = katalog_programu("media", k)
    media = _json(katalog_mediow / "manifest.json")
    if media:
        wiersze.append(
            f"- **Dźwięk i wideo** — kolekcje: {media.get('pozycji') or _pozycje(media)}, pliki: "
            f"{_liczba(int(media.get('liczba_plikow') or 0))} — dźwięki interfejsu, podkłady "
            f"muzyczne, przejścia wideo, LUT-y, zasoby Blendera: `{katalog_mediow}` (asset_library)."
        )

    katalog_3d = katalog_programu("zasoby-3d", k)
    trzy_d = _json(katalog_3d / "manifest.json")
    if trzy_d:
        podsumowanie = trzy_d.get("podsumowanie") or {}
        wiersze.append(
            f"- **3D** — paczki: {podsumowanie.get('pozycji', _pozycje(trzy_d))} "
            f"({podsumowanie.get('rozmiar_gb', '?')} GB) — modele i sceny Kenney, próbki glTF Khronos, "
            f"modele, tekstury i HDRI Poly Haven, materiały PBR ambientCG: `{katalog_3d}`."
        )

    if not wiersze:
        return ""
    wiersze.append(
        "- **Wszystko naraz** — `danaco-zasoby szukaj <fraza>` przez run_program przeszukuje każdą "
        "z tych bibliotek jednym zapytaniem (np. „kawiarnia”, „loading”, „paper texture”)."
    )
    return "\n".join(wiersze)
