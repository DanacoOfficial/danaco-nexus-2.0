"""Katalog stron: ponad tysiąc szablonów otwartych, biblioteki bloków i zestaw Danaco Web Kit.

Do 28 września 2026 były tu też ``site_from_kit`` (witryna generowana skryptem z presetu)
i ``site_from_template`` (gotowa witryna wstawiana do szkicu). Właściciel zdecydował, że
generator stron znika, a szablony nie są modelowi narzucane: agent sam wybiera szablon
w kolekcji, ogląda go i układa stronę przez ``run_program`` z parametrem ``strona``. Został
katalog — z wyszukiwaniem po całej kolekcji, bo ponad tysiąc pozycji nie mieści się w jednym
wyniku — a materiał (motywy, sekcje, presety jako treść, szablony aplikacji) leży dalej
w bibliotece ``web`` programów serwera (``sciezki_programow``).
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

from pydantic import Field

from nexus.sciezki_programow import sciezka_programu
from nexus.tools.base import ToolContext, ToolError, ToolInput, ToolResult, registry

KIT = sciezka_programu("web", "kit")
KOLEKCJA = sciezka_programu("web", "kolekcja")


def _czytaj_json(sciezka: Path) -> Any:
    try:
        return json.loads(sciezka.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def _lista_katalogow(katalog: Path) -> list[str]:
    if not katalog.is_dir():
        return []
    return sorted(p.name for p in katalog.iterdir() if p.is_dir() and not p.name.startswith("_"))


def _presety() -> list[dict[str, Any]]:
    """Presety branżowe z krótkim opisem z ``meta.json`` (gdy preset go ma)."""
    wynik: list[dict[str, Any]] = []
    for nazwa in _lista_katalogow(KIT / "presets"):
        meta = _czytaj_json(KIT / "presets" / nazwa / "meta.json") or {}
        wynik.append(
            {
                "preset": nazwa,
                "opis": str(meta.get("opis") or meta.get("description") or ""),
                "motywy_zalecane": meta.get("motywy") or meta.get("themes") or [],
            }
        )
    return wynik


def _liczba_sekcji() -> int:
    """Ile gotowych sekcji leży w bibliotece (pliki, nie rodziny)."""
    sekcje = KIT / "sections"
    return sum(1 for _ in sekcje.rglob("*.astro")) if sekcje.is_dir() else 0


def _sekcje(igla: str, limit: int) -> list[dict[str, Any]]:
    """Gotowe sekcje po nazwie i opisie — to, czym agent może obłożyć podstronę.

    Do tej pory spis podawał wyłącznie nazwy rodzin („hero”, „pricing”), więc sto
    kilkadziesiąt gotowych sekcji było dla agenta bezimienne i nie dało się żadnej wskazać.
    Katalog bez składnika (``Section.astro``) pomijamy — taka pozycja obiecuje sekcję,
    której nie ma.
    """
    korzen = KIT / "sections"
    if not korzen.is_dir():
        return []
    wynik: list[dict[str, Any]] = []
    for skladnik in sorted(korzen.glob("*/*/Section.astro")):
        katalog = skladnik.parent
        identyfikator = f"{katalog.parent.name}/{katalog.name}"
        meta = _czytaj_json(katalog / "meta.json") or {}
        opis = str(meta.get("description") or meta.get("opis") or "")
        tagi = meta.get("tags") or []
        opisane = f"{identyfikator} {meta.get('name') or ''} {opis} {' '.join(map(str, tagi))}"
        if igla and igla not in opisane.lower():
            continue
        wynik.append(
            {
                "id": identyfikator,
                "nazwa": meta.get("name") or katalog.name,
                "opis": opis[:200],
                "warianty": meta.get("variants") or [],
                "tagi": tagi,
            }
        )
        if len(wynik) >= limit:
            break
    return wynik


def _kroje() -> list[str]:
    """Kroje nagłówków zestawu (od 28.09.2026 w ``kit/kroje``, dawniej przy generatorze)."""
    for kroje in (KIT / "kroje", KIT / "core" / "kroje", KIT / "themes" / "_tools" / "kroje"):
        if not kroje.is_dir():
            continue
        # Kroje leżą jako pliki `Rodzina.woff2` (i `Rodzina-Italic.woff2`), dawniej jako katalogi.
        rodziny = {plik.name.split(".")[0].removesuffix("-Italic") for plik in kroje.glob("*.woff2")}
        return sorted(rodziny) or _lista_katalogow(kroje)
    return []


def _kolekcja() -> dict[str, Any]:
    """Kolekcja szablonów i bibliotek bloków (projekty otwarte, każdy z licencją).

    Zbiorczy wykaz (``kolekcja.json``) bywa nieobecny — wtedy czytamy ``meta.json`` każdego
    szablonu. Bez tego narzędzie zgłaszało zero szablonów, choć na dysku leżało ich
    kilkadziesiąt, w tym kilkadziesiąt z gotową, zbudowaną witryną.
    """
    # Pierwszeństwo ma stan na dysku: zbiorczy wykaz bywa starszy od kolekcji (dochodzą
    # nowe szablony), a narzędzie ma mówić, co naprawdę da się dziś wziąć.
    pozycje: list[Any] = [
        meta
        for katalog in sorted((KOLEKCJA / "szablony").glob("*/meta.json"))
        if isinstance(meta := _czytaj_json(katalog), dict)
    ]
    if not pozycje:
        dane = _czytaj_json(KOLEKCJA / "kolekcja.json") or _czytaj_json(KIT / "catalog" / "kolekcja.json")
        pozycje = dane.get("templates") or [] if isinstance(dane, dict) else []
    szablony = [
        {
            "id": pozycja.get("id"),
            "nazwa": pozycja.get("nazwa"),
            "stos": pozycja.get("stos"),
            "charakter": sorted(set(pozycja.get("charakter") or []))
            if isinstance(pozycja.get("charakter"), list)
            else pozycja.get("charakter"),
            "licencja": pozycja.get("licencja"),
            "liczba_stron": pozycja.get("liczba_stron"),
            # Gotowa witryna = zbudowane pliki w ``witryna/``; reszta ma źródła do zbudowania.
            "gotowa_witryna": (KOLEKCJA / "szablony" / str(pozycja.get("id")) / "witryna").is_dir(),
            "opis": str(pozycja.get("opis") or "")[:200],
        }
        for pozycja in pozycje
        if isinstance(pozycja, dict)
    ]
    return {
        "szablony": szablony,
        "biblioteki_blokow": _lista_katalogow(KOLEKCJA / "bloki"),
    }


def _szukaj_szablonow(
    szablony: list[dict[str, Any]], zapytanie: str, tylko_gotowe: bool, limit: int
) -> list[dict[str, Any]]:
    """Szablony pasujące do wszystkich słów zapytania; trafienie w nazwie waży więcej niż w opisie."""
    slowa = [slowo for slowo in re.split(r"[^\w]+", zapytanie.lower()) if slowo]
    wyniki: list[tuple[int, dict[str, Any]]] = []
    for szablon in szablony:
        if tylko_gotowe and not szablon.get("gotowa_witryna"):
            continue
        nazwa = f"{szablon.get('id', '')} {szablon.get('nazwa', '')}".lower()
        reszta = " ".join(
            str(czesc)
            for czesc in (szablon.get("opis"), szablon.get("stos"), szablon.get("charakter"))
            if czesc
        ).lower()
        if not all(slowo in nazwa or slowo in reszta for slowo in slowa):
            continue
        punkty = sum(3 if slowo in nazwa else 1 for slowo in slowa)
        punkty += 1 if szablon.get("gotowa_witryna") else 0
        wyniki.append((punkty, szablon))
    wyniki.sort(key=lambda para: (-para[0], str(para[1].get("id", "")).lower()))
    return [szablon for _, szablon in wyniki[:limit]]


class KatalogInput(ToolInput):
    szczegoly: bool = Field(
        False,
        description="Dołącz szablony kolekcji (z licencjami) — pasujące do szukaj_szablonu albo pierwsze "
        "z listy; kolekcja ma ponad tysiąc pozycji, więc wynik ogranicza limit_szablonow.",
    )
    szukaj_szablonu: str = Field(
        "",
        max_length=80,
        description="Słowa, po których szukasz szablonu w nazwie, opisie, stosie i charakterze "
        "(np. „restaurant”, „portfolio”, „saas landing”, „astro blog”, „dashboard”). Pusto = bez filtra.",
    )
    tylko_gotowe: bool = Field(
        False,
        description="true = tylko szablony z gotową, zbudowaną witryną (pliki w witryna/, gotowe do "
        "wstawienia przez run_program z parametrem strona); pozostałe mają źródła do zbudowania.",
    )
    limit_szablonow: int = Field(30, ge=1, le=200, description="Ile szablonów zwrócić.")
    szukaj_sekcji: str = Field(
        "",
        max_length=60,
        description=(
            "Fragment nazwy, opisu albo tagu sekcji (np. „cennik”, „opinie”, „hero”, „faq”). "
            "Pusto = początek spisu sekcji."
        ),
    )
    limit_sekcji: int = Field(
        25, ge=1, le=120, description="Ile gotowych sekcji wypisać (spis ma sto kilkadziesiąt pozycji)."
    )


@registry.register(
    "site_kit_catalog",
    """Katalog tego, z czego można zbudować witrynę: ponad tysiąc szablonów otwartych (z licencjami,
stosem i opisem; wyszukiwanie polem szukaj_szablonu), biblioteki bloków oraz zestaw Danaco Web Kit
— presety branżowe, motywy, kroje nagłówkowe, nazwane sekcje z opisami i szablony aplikacji.
Nic nie jest narzucone: przeglądasz kilka kandydatów i wybierasz to, co najlepiej pasuje do
zadania i marki użytkownika.""",
    KatalogInput,
)
def site_kit_catalog(ctx: ToolContext, args: KatalogInput) -> ToolResult:
    if not KIT.is_dir():
        raise ToolError("Zestaw Danaco Web Kit nie jest zainstalowany na tym serwerze.")
    kolekcja = _kolekcja()
    dane: dict[str, Any] = {
        "presety": _presety(),
        "motywy": _lista_katalogow(KIT / "themes"),
        "kroje_naglowkow": _kroje(),
        # Rodziny sekcji (katalogi) i liczba gotowych sekcji w środku: samo „22 rodzaje”
        # zaniżało obraz zestawu, w którym leży sto kilkadziesiąt gotowych sekcji.
        "rodzaje_sekcji": _lista_katalogow(KIT / "sections"),
        "liczba_sekcji": _liczba_sekcji(),
        "sekcje": _sekcje(args.szukaj_sekcji.strip().lower(), args.limit_sekcji),
        "szablony_aplikacji": _lista_katalogow(KIT / "apps"),
        "kolekcja_szablonow": len(kolekcja["szablony"]),
        "biblioteki_blokow": kolekcja["biblioteki_blokow"],
    }
    if args.szczegoly or args.szukaj_szablonu.strip() or args.tylko_gotowe:
        dane["kolekcja"] = _szukaj_szablonow(
            kolekcja["szablony"], args.szukaj_szablonu, args.tylko_gotowe, args.limit_szablonow
        )
    podsumowanie = (
        f"Web Kit: {len(dane['presety'])} presetów branżowych, {len(dane['motywy'])} motywów, "
        f"{dane['liczba_sekcji']} sekcji w {len(dane['rodzaje_sekcji'])} rodzinach, "
        f"{dane['kolekcja_szablonow']} szablonów w kolekcji "
        f"({sum(1 for s in kolekcja['szablony'] if s['gotowa_witryna'])} z gotową witryną)."
    )
    return ToolResult(dane, podsumowanie)


__all__ = ["site_kit_catalog"]
