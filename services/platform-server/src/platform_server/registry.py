# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/platform-server/src/platform_server/registry.py
# Responsibility:   Implements registry.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Rejestr składników `components.json`: jedyne źródło nazw, kont, portów, ról i limitów usług."""

from __future__ import annotations

import json
import re
from collections.abc import Iterator
from pathlib import Path
from typing import Any

from .errors import BladSzablonu

PLIK_REJESTRU = Path(__file__).resolve().parent / "components.json"
SRODOWISKA = ("produkcja", "test", "przedsionek")
PRZYROSTEK_SRODOWISKA = {"produkcja": "", "test": "-test", "przedsionek": "-przedsionek"}
LICZBA_SKLADNIKOW = 26
POCZATEK_BLOKU_PORTOW = 9200
ROZMIAR_BLOKU_PORTOW = 10
PULA_PRZEDSIONKOW = range(9460, 9500)
KLUCZE_LIMITOW = ("MemoryHigh", "MemoryMax", "TasksMax", "CPUWeight", "MemorySwapMax", "OOMPolicy")
KLUCZE_PAMIECI = ("MemoryHigh", "MemoryMax", "TasksMax")
_JEDNOSTKI_PAMIECI = {"K": 1024, "M": 1024**2, "G": 1024**3}
_PAMIEC = re.compile(r"(\d+)([KMG])")
_PROCENT = re.compile(r"(\d+)%")

def wczytaj_rejestr(sciezka: Path = PLIK_REJESTRU) -> list[dict[str, Any]]:
    """Rejestr jako lista składników; błędny JSON albo kształt kończy się `BladSzablonu`."""
    try:
        rejestr = json.loads(sciezka.read_text(encoding="utf-8"))
    except json.JSONDecodeError as blad:
        raise BladSzablonu(f"{sciezka.name}: niepoprawny JSON ({blad})") from blad
    if not isinstance(rejestr, list) or not all(isinstance(wpis, dict) for wpis in rejestr):
        raise BladSzablonu(f"{sciezka.name}: oczekiwano listy składników")
    return rejestr


def nazwa_jednostki(jednostka: dict[str, Any], srodowisko: str) -> str:
    """Funkcja zwraca nazwę jednostki w środowisku według konwencji z platform.md 5.1.1."""
    if jednostka.get("nazwa_niestandardowa"):
        return str(jednostka["nazwa"])
    return str(jednostka["nazwa"]) + PRZYROSTEK_SRODOWISKA[srodowisko]


def jednostki_srodowiska(skladnik: dict[str, Any], srodowisko: str) -> list[dict[str, Any]]:
    return [j for j in skladnik["jednostki"] if srodowisko in j["srodowiska"]]


def nazwy_wszystkich_jednostek(rejestr: list[dict[str, Any]]) -> Iterator[tuple[str, str]]:
    """Funkcja zwraca pary (składnik, nazwa jednostki) dla wszystkich środowisk, z `target` i
    `.timer`."""
    for skladnik in rejestr:
        for jednostka in skladnik["jednostki"]:
            for srodowisko in jednostka["srodowiska"]:
                yield skladnik["id_kodu"], nazwa_jednostki(jednostka, srodowisko)


def bajty(wartosc: str, pamiec_calkowita: int) -> int:
    """Funkcja zwraca wartość `MemoryHigh`/`MemoryMax` (`512M`, `2G`, `40%`) w bajtach."""
    procent = _PROCENT.fullmatch(wartosc)
    if procent:
        return pamiec_calkowita * int(procent.group(1)) // 100
    pamiec = _PAMIEC.fullmatch(wartosc)
    if not pamiec:
        raise BladSzablonu(f"nieznany zapis pamięci: {wartosc}")
    return int(pamiec.group(1)) * _JEDNOSTKI_PAMIECI[pamiec.group(2)]


def limity_przedsionkow(limity: dict[str, Any]) -> dict[str, Any]:
    """Funkcja zwraca limity przedsionka: połowę wartości produkcji (platform.md 5.4)."""
    wynik = dict(limity)
    for klucz in KLUCZE_PAMIECI:
        wartosc = limity[klucz]
        if isinstance(wartosc, int):
            wynik[klucz] = max(wartosc // 2, 1)
        elif wartosc.endswith("%"):
            wynik[klucz] = f"{int(wartosc[:-1]) // 2}%"
        else:
            kilobajty = bajty(wartosc, 0) // 2 // 1024
            wynik[klucz] = f"{kilobajty // 1024}M" if kilobajty % 1024 == 0 else f"{kilobajty}K"
    return wynik


def porty_produkcji(skladnik: dict[str, Any]) -> dict[str, int]:
    return dict(skladnik["porty"].get("produkcja", {}))


def wszystkie_porty(skladnik: dict[str, Any]) -> Iterator[int]:
    """Funkcja zwraca każdy numer portu składnika: środowiska i porty lokalne."""
    for porty in skladnik["porty"].values():
        if isinstance(porty, dict):
            yield from porty.values()

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
