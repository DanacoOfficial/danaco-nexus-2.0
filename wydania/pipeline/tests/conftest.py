# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
"""Wspólne przygotowanie rejestru próbnego w katalogu tymczasowym."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from nexus_releases.channels import przestaw_kanal
from nexus_releases.release_integrity import NAZWA_ZAMKA
from nexus_releases.storage import Magazyn, magazyn_ekosystemu, magazyn_skladnika
from nexus_releases.version import NAZWA_MANIFESTU, zapisz_manifest

#: Wersje w kolejności budowy (nazwy sortują się jak daty).
WERSJE = [f"2026010{numer}-120000-abc{numer:04d}" for numer in range(1, 9)]


def zaloz_wersje(magazyn: Magazyn, wersje: list[str]) -> None:
    for wersja in wersje:
        (magazyn.wersje / wersja / "files").mkdir(parents=True)


@pytest.fixture
def magazyn(tmp_path: Path) -> Magazyn:
    """Magazyn składnika `identity` z ośmioma wersjami i bez kanałów."""
    magazyn = magazyn_skladnika(tmp_path / "releases", "identity", tmp_path / "locks")
    zaloz_wersje(magazyn, WERSJE)
    return magazyn


BRAKUJACA = "20991231-000000-abcdef0"


def zbuduj_wersje(magazyn: Magazyn, wersja: str, *, z_suma: bool = True) -> Path:
    """Wersja z plikiem, manifestem sum i (opcjonalnie) sumą manifestu w manifest.json."""
    korzen = magazyn.wersje / wersja
    pliki = korzen / "files"
    pliki.mkdir(parents=True, exist_ok=True)
    (pliki / "app.py").write_text(f"print({wersja!r})\n")
    suma = zapisz_manifest(pliki, korzen / NAZWA_MANIFESTU)
    if z_suma:
        (korzen / "manifest.json").write_text(json.dumps({"files_manifest_sha256": suma}))
    return korzen


@pytest.fixture
def rejestr(magazyn: Magazyn) -> Magazyn:
    """Składnik `identity`: trzy zbudowane wersje, przedsionek i wewnętrzna z poprzednią."""
    for wersja in WERSJE[:3]:
        zbuduj_wersje(magazyn, wersja)
    for wersja in WERSJE[:3]:
        przestaw_kanal(magazyn, "internal", wersja, czekaj_s=0)
    przestaw_kanal(magazyn, "staging", WERSJE[2], czekaj_s=0)
    return magazyn


def zbuduj_ekosystem(rejestr: Path, blokady: Path, wersja: str, zamek: object) -> Magazyn:
    magazyn = magazyn_ekosystemu(rejestr, blokady)
    (magazyn.wersje / wersja).mkdir(parents=True, exist_ok=True)
    (magazyn.wersje / wersja / NAZWA_ZAMKA).write_text(json.dumps(zamek))
    przestaw_kanal(magazyn, "production", wersja, czekaj_s=0)
    return magazyn
