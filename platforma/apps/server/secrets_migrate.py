# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
"""Przeniesienie sekretów z `produkcja/konfiguracja` obecnego systemu do katalogów `sekrety/`.

Wartości są kopiowane w procesie bajt po bajcie (bez filtra znaków i bez wypisywania); plik
źródłowy znika dopiero po zapisie i porównaniu skrótów wszystkich miejsc docelowych.
"""

from __future__ import annotations

import hashlib
from collections.abc import Iterable
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from .secrets_manifest import Sekret, znajdz
from .secrets_write import BladSekretu, zapisz_sekret

# Nazwa pliku w `konfiguracja/` obecnego systemu -> (składnik, nazwa w manifeście). Pozostałe pliki
# (`google-api-key`, `vapid`, `oidc-klucze/`, `*.env`) dostają miejsce przy migracji swojego składnika.
PRZENIESIENIA: dict[str, tuple[tuple[str, str], ...]] = {
    "chmura-sso-sekret": (("cloud", "chmura-sso-sekret"),),
    "chmura-token": (("cloud", "chmura-token"),),
    "nexus-one-sync-sekret": (("one", "sync-sekret"), ("identity", "one-sync-sekret")),
    "stripe-klucz": (("billing", "stripe-secret-key"),),
    "stripe-webhook": (("billing", "stripe-webhook-secret"),),
}


@dataclass(frozen=True)
class Krok:
    zrodlo: Path
    cele: tuple[Sekret, ...]
    wynik: str


def _skrot(sciezka: Path) -> str:
    return hashlib.sha256(sciezka.read_bytes()).hexdigest()


def _cele(rejestr: list[dict[str, Any]], srodowisko: str, nazwa: str) -> tuple[Sekret, ...]:
    cele = []
    for skladnik, sekret in PRZENIESIENIA[nazwa]:
        cel = znajdz(rejestr, srodowisko, skladnik, sekret)
        if cel is None:
            raise BladSekretu(f"{skladnik}/{sekret}: nazwy nie ma w manifeście sekretów rejestru")
        cele.append(cel)
    return tuple(cele)


def _przenies(zrodlo: Path, cele: Iterable[Sekret], korzen: Path) -> None:
    with open(zrodlo, encoding="utf-8", newline="") as plik:
        tresc = plik.read()
    skrot = _skrot(zrodlo)
    zapisane = []
    for cel in cele:
        zapisz_sekret(cel.sciezka(korzen), tresc, cel.wlasciciel)
        zapisane.append(cel.sciezka(korzen))
    if any(_skrot(sciezka) != skrot for sciezka in zapisane):
        raise BladSekretu(f"{zrodlo.name}: zapisana wartość różni się od źródła, źródło zostaje")
    zrodlo.unlink()


def przenies(
    rejestr: list[dict[str, Any]],
    zrodlo: Path,
    korzen: Path,
    srodowisko: str,
    wykonaj: bool,
) -> list[Krok]:
    """Plan albo wykonanie przeniesienia; bez `wykonaj` niczego nie zapisuje ani nie kasuje."""
    kroki = []
    for plik in sorted(zrodlo.iterdir()):
        if plik.name not in PRZENIESIENIA:
            kroki.append(Krok(plik, (), "pominieto: brak miejsca w manifeście"))
            continue
        cele = _cele(rejestr, srodowisko, plik.name)
        if not plik.is_file() or plik.is_symlink():
            kroki.append(Krok(plik, cele, "pominieto: to nie jest zwykły plik"))
            continue
        if wykonaj:
            _przenies(plik, cele, korzen)
        kroki.append(Krok(plik, cele, "przeniesiono" if wykonaj else "plan"))
    return kroki
