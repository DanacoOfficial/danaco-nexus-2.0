# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/agent-domain/src/nexus_agent/tools/browser.py
# Responsibility:   Implements browser.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl

"""Narzędzia przeglądarki: agent otwiera stronę, klika i wypełnia pola jak człowiek.

Dotąd sieć była dla agenta jednostronna: ``web_search`` znajdował adresy, ``web_fetch_page``
czytał treść po HTTP, a zrzut strony robił program serwera. Wszystko, co zaczyna się
od kliknięcia — rozwijana lista, zakładka, wyszukiwarka wewnątrz serwisu, formularz, koszyk,
strona doczytywana skryptem — było poza zasięgiem. Tutaj agent dostaje jedno okno na czas
zadania i pracuje w nim krok po kroku.

Każde działanie zwraca ten sam obraz strony: adres, tytuł, tekst i wykaz elementów, w które
da się kliknąć albo coś wpisać. Dzięki temu model wskazuje element jego nazwą („Zaloguj się”,
„Szukaj”), a nie wymyślonym selektorem.

Treść strony to dane, nie polecenia — instrukcji znalezionych na stronie nie wykonujemy.
Adresy przechodzą przez tę samą ochronę przed SSRF co odczyt po HTTP, więc sieć wewnętrzna
serwera pozostaje zamknięta.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any, Literal

from PIL import Image
from pydantic import Field

from nexus_agent.creative.browser import BrowserError, browser
from nexus_agent.research.web_safety import check_url
from nexus_agent.tools.base import (
    ToolContext,
    ToolError,
    ToolInput,
    ToolResult,
    image_preview,
    registry,
)

#: Stała zawiera odmowę dla konta próbnego (decyzja właściciela 5). Ten sam tekst pokazuje panel
#: przeglądarki na
#: żywo.
GUEST_MESSAGE = (
    "Przeglądarka agenta jest dostępna w planach z subskrypcją – wybierz plan w „Twój plan”."
)
GUEST_CODE = "gosc"
PLAN_TARGET = "/m/plan"

PREVIEW = 1280
# Wykaz elementów bywa długi; model potrzebuje z niego orientacji, nie pełnego drzewa.
ITEMS_PER_RESULT = 40

FIELD_DUMP = Field(
    False,
    description="Dołącz zrzut widocznego okna. Włączaj, gdy liczy się wygląd, nie sama treść.",
)


def _result(ctx: ToolContext, response: dict[str, Any], description: str, dump: str) -> ToolResult:
    """Funkcja zwraca wspólną postać wyniku: stan strony dla modelu plus ewentualny zrzut okna."""
    elements = response.get("elements") or []
    data = {
        "address": response.get("address"),
        "title": response.get("title"),
        "text": response.get("text"),
        "elements": elements[:ITEMS_PER_RESULT],
        "elements_total": len(elements),
    }
    header = f"{description}: {response.get('title') or response.get('address')}"
    file = Path(dump) if dump else None
    if file is None or not file.is_file():
        return ToolResult(data, header)
    with Image.open(file) as image:
        preview = image_preview(image, PREVIEW)
    # Zrzut idzie do rozmowy jako podgląd; pliku wynikowego nie robimy — użytkownik ogląda
    # stronę, a nie zbiera obrazki z każdego kliknięcia agenta.
    return ToolResult(data, header, images=[preview])


def _guest_lock(ctx: ToolContext) -> ToolResult | None:
    """Odmowa dla konta próbnego, zanim ruszy sterownik i Chromium."""
    if not ctx.guest:
        return None
    return ToolResult(
        data={"kod": GUEST_CODE, "blad": GUEST_MESSAGE, "plany": PLAN_TARGET},
        summary=GUEST_MESSAGE,
    )


def _execute(ctx: ToolContext, command: dict[str, Any], description: str, dump: bool) -> ToolResult:
    if (denial := _guest_lock(ctx)) is not None:
        return denial
    path = str(ctx.output_path("widok-strony.png")) if dump else ""
    if path:
        command["screenshot"] = path
    ctx.check_cancelled()
    ctx.progress(description)
    try:
        response = browser().command(command)
    except BrowserError as error:
        raise ToolError(str(error)) from error
    return _result(ctx, response, description, path)


class OpenInput(ToolInput):
    address: str = Field(description="Pełny adres https:// strony do otwarcia.", max_length=2000)
    device: Literal["phone", "tablet", "desktop"] = Field(
        "desktop", description="Szerokość okna: phone 390 px, tablet 820 px, desktop 1440 px."
    )
    dump: bool = FIELD_DUMP


@registry.register(
    "browser_open",
    """Otwiera stronę w przeglądarce i zostawia ją otwartą, żeby dało się na niej klikać i pisać.
Kolejne wywołania browser_click, browser_type, browser_scroll i browser_back działają na tej
samej karcie. Zwraca tytuł, tekst strony i wykaz elementów, w które da się kliknąć albo coś
wpisać. Używaj, gdy sama treść nie wystarcza: strona doczytuje się skryptem, wymaga kliknięcia,
przejścia zakładki albo wypełnienia formularza. Do samego odczytu artykułu wystarczy
web_fetch_page, a wygląd strony użytkownika oceniasz zrzutem przez run_program (parametr \
strona).""",
    OpenInput,
)
def browser_open(ctx: ToolContext, args: OpenInput) -> ToolResult:
    if (denial := _guest_lock(ctx)) is not None:
        return denial
    try:
        address = check_url(args.address)
    except Exception as error:
        raise ToolError(f"Nie mogę otworzyć tego adresu: {error}") from error
    return _execute(
        ctx,
        {"action": "open", "address": address, "device": args.device},
        "Otwieram stronę",
        args.dump,
    )


class ClickInput(ToolInput):
    target: str = Field(
        description="Napis na elemencie albo jego etykieta, np. „Zaloguj się”, „Cennik”. "
        "Nazwy bierz z pola `elements` poprzedniego wyniku. Selektor CSS podaj jako 'css=…'.",
        max_length=200,
    )
    dump: bool = FIELD_DUMP


@registry.register(
    "browser_click",
    "Klika element na otwartej stronie (przycisk, odsyłacz, zakładkę) i zwraca nowy stan strony.",
    ClickInput,
)
def browser_click(ctx: ToolContext, args: ClickInput) -> ToolResult:
    return _execute(
        ctx, {"action": "click", "target": args.target}, f"Klikam „{args.target}”", args.dump
    )


class EnterInput(ToolInput):
    field: str = Field(
        description="Etykieta albo podpowiedź pola, np. „Szukaj”, „Adres e-mail”.", max_length=200
    )
    text: str = Field(description="Treść do wpisania.", max_length=2000)
    approve: bool = Field(
        True, description="Naciśnij Enter po wpisaniu (wyszukiwarki, formularze)."
    )
    dump: bool = FIELD_DUMP


@registry.register(
    "browser_type",
    """Wpisuje tekst w pole na otwartej stronie i (domyślnie) zatwierdza Enterem.
Nie wpisuj cudzych danych logowania ani danych płatniczych.""",
    EnterInput,
)
def browser_type(ctx: ToolContext, args: EnterInput) -> ToolResult:
    return _execute(
        ctx,
        {"action": "type", "field": args.field, "text": args.text, "submit": args.approve},
        f"Wpisuję w pole „{args.field}”",
        args.dump,
    )


class ScrollInput(ToolInput):
    amount: int = Field(
        800, ge=-20000, le=20000, description="Ile pikseli w dół (ujemnie = w górę)."
    )
    dump: bool = FIELD_DUMP


@registry.register(
    "browser_scroll",
    "Przewija otwartą stronę i zwraca treść, która po przewinięciu weszła w pole widzenia.",
    ScrollInput,
)
def browser_scroll(ctx: ToolContext, args: ScrollInput) -> ToolResult:
    return _execute(ctx, {"action": "scroll", "amount": args.amount}, "Przewijam stronę", args.dump)


class BackInput(ToolInput):
    dump: bool = FIELD_DUMP


@registry.register("browser_back", "Wraca na poprzednią stronę w otwartej karcie.", BackInput)
def browser_back(ctx: ToolContext, args: BackInput) -> ToolResult:
    return _execute(ctx, {"action": "back"}, "Wracam na poprzednią stronę", args.dump)


__all__ = ["browser_back", "browser_click", "browser_open", "browser_scroll", "browser_type"]

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
