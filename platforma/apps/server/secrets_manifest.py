# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
"""Manifest nazw sekretów: które pliki leżą w katalogu `secrets/` składnika i kto je czyta.

Źródłem nazw jest pole `sekrety` wpisów `apps/services/components.json`; tu dochodzą tylko właściciele
plików i okresy rotacji z architektura-platforma.md, rozdział „Sekrety: miejsca i rotacja”.
"""

from __future__ import annotations

import re
from collections.abc import Iterable, Iterator
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from services.registry import SRODOWISKA

# Usługi wspólne środowisk (PostgreSQL, Qdrant, Valkey) należą do platformy głównej nexus-home
# (rozstrzygnięcie „Układ projektu i repozytoriów Nexus 2.0”): dane w environments/<staging|production>/nexus-home/data.
KORZEN_SRODOWISK = Path("/danaco-nexus/danaco-projects/danaco-nexus-2.0/environments")
#: element, do którego należą usługi wspólne środowiska
ELEMENT_USLUG_WSPOLNYCH = "nexus-home"
ETAP_SRODOWISKA = {"production": "production", "staging": "staging", "test": "test"}
# Sekrety leżą poza projektem (rozstrzygnięcie „Zasoby systemowe Nexus 2.0”): ten sam układ katalogów, inny korzeń.
KORZEN_SEKRETOW = Path("/etc/danaco/secrets/danaco-nexus-2.0")
# Identyfikator środowiska w rejestrze → katalog środowiska (rozstrzygnięcie „Układ projektu i katalogów”, glossary-names.md).
KATALOG_SRODOWISKA = {"produkcja": "production", "test": "test", "przedsionek": "staging"}
KATALOG_SEKRETOW = "secrets"
WLASCICIEL_DOMYSLNY = "root"
# Plik czyta test dymny uruchamiany przez konto potoku (architektura-platforma.md, rozdział „Sekrety: miejsca i rotacja”).
WLASCICIELE_WYJATKI = {
    "dym-konto-free.env": "danaco-nexus-pipeline",
    "dym-konto-premium.env": "danaco-nexus-pipeline",
}
OKRES_VALKEY_DNI = 180
OKRES_KLUCZA_USLUGI_DNI = 365
OKRES_QDRANT_DNI = 90
OKRES_STRIPE_DNI = 365
NAZWY_STRIPE = frozenset({"stripe-secret-key", "stripe-webhook-secret"})
_KLUCZ_USLUGI = re.compile(r"klucz(-[a-z]+)?-uslugi\.pem")
POPRZEDNI = "-previous"
OKRES_KLUCZA_PODPISU_DNI = 365
OKRES_TOKENU_NPM_DNI = 180


@dataclass(frozen=True)
class MiejsceSekretow:
    """Katalog sekretów potoku i kluczy podpisu klientów, wskazywany w poleceniach nazwą `grupa`."""

    grupa: str
    katalog: str
    wlasciciel: str


@dataclass(frozen=True)
class SekretPotoku:
    grupa: str
    nazwa: str
    okres_dni: int | None
    wymagany: bool = True


@dataclass(frozen=True)
class KatalogPotoku:
    sciezka: str
    wlasciciel: str
    tryb: int


# Układ pod `KORZEN_SEKRETOW` (architektura-platforma.md, rozdział „Sekrety: miejsca i rotacja”; rozstrzygnięcie „Zasoby systemowe Nexus 2.0”).
KATALOGI_POTOKU = (
    KatalogPotoku("pipeline", "danaco-nexus-pipeline", 0o700),
    KatalogPotoku("pipeline/secrets", "danaco-nexus-pipeline", 0o700),
    KatalogPotoku("runners", "root", 0o700),
    KatalogPotoku("runners/release-secrets", "danaco-nexus-releases", 0o700),
)
MIEJSCA_POTOKU = {
    m.grupa: m
    for m in (
        MiejsceSekretow("pipeline", "pipeline/secrets", "danaco-nexus-pipeline"),
        MiejsceSekretow("releases", "runners/release-secrets", "danaco-nexus-releases"),
    )
}
# Token npm powstaje w kroku „Rejestr pakietów (architektura-nexus.md, załącznik „Rejestr pakietów”)”, więc do tego czasu jego brak nie jest błędem.
SEKRETY_POTOKU = (
    SekretPotoku("pipeline", "release-signing.key", OKRES_KLUCZA_PODPISU_DNI),
    SekretPotoku("pipeline", "release-signing.password", OKRES_KLUCZA_PODPISU_DNI),
    SekretPotoku("pipeline", "npm-publish.token", OKRES_TOKENU_NPM_DNI, wymagany=False),
)
# Klucz publiczny podpisu wydań leży obok katalogu sekretów i jest czytelny dla wszystkich kont.
KLUCZ_PUBLICZNY_PODPISU = "pipeline/release-signing.pub"


@dataclass(frozen=True)
class Sekret:
    srodowisko: str
    skladnik: str
    nazwa: str
    wlasciciel: str
    okres_dni: int | None

    def katalog(self, korzen: Path = KORZEN_SRODOWISK) -> Path:
        return katalog_sekretow(korzen, self.srodowisko, self.skladnik)

    def sciezka(self, korzen: Path = KORZEN_SRODOWISK) -> Path:
        return self.katalog(korzen) / self.nazwa


def korzen_sekretow(korzen: Path) -> Path:
    """Korzeń serwera kieruje sekrety do `KORZEN_SEKRETOW`; korzeń podany wprost obejmuje oba."""
    return KORZEN_SEKRETOW if korzen == KORZEN_SRODOWISK else korzen


def katalog_sekretow(korzen: Path, srodowisko: str, skladnik: str) -> Path:
    return korzen_sekretow(korzen) / KATALOG_SRODOWISKA[srodowisko] / skladnik / KATALOG_SEKRETOW


def katalog_danych_wspolnych(korzen: Path, instancja: str) -> Path:
    """Dane usług wspólnych środowiska `instancja` (production, staging, test)."""
    return korzen / ETAP_SRODOWISKA[instancja] / ELEMENT_USLUG_WSPOLNYCH / "data"


def katalog_wspolny(korzen: Path, instancja: str) -> Path:
    return korzen_sekretow(korzen) / instancja / "shared" / KATALOG_SEKRETOW


def okres_rotacji(nazwa: str) -> int | None:
    """Okres rotacji w dniach albo None, gdy dla nazwy nie ustalono okresu."""
    if nazwa == "valkey-haslo":
        return OKRES_VALKEY_DNI
    if _KLUCZ_USLUGI.fullmatch(nazwa):
        return OKRES_KLUCZA_USLUGI_DNI
    if nazwa == "qdrant-token":
        return OKRES_QDRANT_DNI
    if nazwa in NAZWY_STRIPE:
        return OKRES_STRIPE_DNI
    return None


def wlasciciel_pliku(nazwa: str) -> str:
    return WLASCICIELE_WYJATKI.get(nazwa, WLASCICIEL_DOMYSLNY)


def klucz_uslugi(nazwa: str) -> bool:
    """Czy nazwa to klucz prywatny klienta usługi (`private_key_jwt`)."""
    return bool(_KLUCZ_USLUGI.fullmatch(nazwa))


def manifest(
    rejestr: Iterable[dict[str, Any]], srodowiska: Iterable[str] = SRODOWISKA
) -> Iterator[Sekret]:
    """Wszystkie sekrety rejestru w kolejności składników, środowisk i nazw."""
    srodowiska = tuple(srodowiska)
    for skladnik in rejestr:
        for srodowisko in srodowiska:
            for nazwa in skladnik["sekrety"]:
                yield Sekret(
                    srodowisko,
                    skladnik["id_kodu"],
                    nazwa,
                    wlasciciel_pliku(nazwa),
                    okres_rotacji(nazwa),
                )


def znajdz(
    rejestr: Iterable[dict[str, Any]], srodowisko: str, skladnik: str, nazwa: str
) -> Sekret | None:
    for sekret in manifest(rejestr, (srodowisko,)):
        if sekret.skladnik == skladnik and sekret.nazwa == nazwa:
            return sekret
    return None
