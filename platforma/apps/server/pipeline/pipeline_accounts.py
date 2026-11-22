# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
"""Konta i grupy potoku, runnerów i rejestru pakietów z `pipeline-accounts.json`."""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from services.registry import KONTA_ZAJETE, wczytaj_rejestr

from .. import accounts
from ..errors import BladBlokady

PLIK_KONT = Path(__file__).resolve().parent / "pipeline-accounts.json"
ZAKRES_UID = range(1400, 1410)
GRUPY_ZABRONIONE_RUNNEROM = frozenset(
    accounts.GRUPA_GNIAZD[k] for k in ("produkcja", "przedsionki")
)


@dataclass(frozen=True)
class KontaPotoku:
    plan: accounts.PlanKont
    runnery: tuple[str, ...]


def wczytaj_opis(sciezka: Path = PLIK_KONT) -> dict[str, Any]:
    with sciezka.open(encoding="utf-8") as plik:
        return json.load(plik)


def _sprawdz_wpis(wpis: dict[str, Any], znane_grupy: set[str]) -> None:
    nazwa, uid = wpis["nazwa"], wpis["uid"]
    if nazwa in KONTA_ZAJETE or len(nazwa) > accounts.DLUGOSC_NAZWY_KONTA:
        raise BladBlokady(f"konto {nazwa}: zajęte przez obecny system albo za długie")
    if uid not in ZAKRES_UID:
        raise BladBlokady(f"konto {nazwa}: UID {uid} poza zakresem potoku 1400-1409")
    nieznane = set(wpis["grupy"]) - znane_grupy
    if nieznane:
        raise BladBlokady(f"konto {nazwa}: nieznane grupy {', '.join(sorted(nieznane))}")
    if wpis["runner"] and set(wpis["grupy"]) & GRUPY_ZABRONIONE_RUNNEROM:
        raise BladBlokady(f"konto {nazwa}: runner nie może należeć do grup gniazd usług")


def _sprawdz_kolizje(wpisy: list[dict[str, Any]], rejestr: list[dict[str, Any]]) -> None:
    uslugi = accounts.zbuduj_plan(rejestr).konta
    zajete_uid = {k.uid for k in uslugi}
    zajete_nazwy = {k.nazwa for k in uslugi}
    for wpis in wpisy:
        if wpis["uid"] in zajete_uid or wpis["nazwa"] in zajete_nazwy:
            raise BladBlokady(f"konto {wpis['nazwa']}: UID albo nazwa jak konto usługi z rejestru")
    if len({w["uid"] for w in wpisy}) != len(wpisy) or len({w["nazwa"] for w in wpisy}) != len(
        wpisy
    ):
        raise BladBlokady("konta potoku: powtórzony UID albo nazwa")


def zbuduj_konta_potoku(
    opis: dict[str, Any] | None = None, rejestr: list[dict[str, Any]] | None = None
) -> KontaPotoku:
    opis = opis or wczytaj_opis()
    rejestr = rejestr if rejestr is not None else wczytaj_rejestr()
    znane = set(opis["grupy"]) | set(accounts.GRUPA_GNIAZD.values())
    for wpis in opis["konta"]:
        _sprawdz_wpis(wpis, znane)
    _sprawdz_kolizje(opis["konta"], rejestr)
    lista = tuple(
        accounts.Konto(w["nazwa"], w["uid"], tuple(w["grupy"]), w["katalog_domowy"])
        for w in opis["konta"]
    )
    grupy_wspolne = tuple(
        accounts.Grupa(n, None) for n in (*opis["grupy"], accounts.GRUPA_GNIAZD["ci"])
    )
    grupy_glowne = tuple(accounts.Grupa(k.nazwa, k.uid) for k in lista)
    runnery = tuple(w["nazwa"] for w in opis["konta"] if w["runner"])
    return KontaPotoku(accounts.PlanKont(grupy_wspolne + grupy_glowne, lista), runnery)


def rozbieznosci(plan: accounts.PlanKont, stan: accounts.StanSystemu | None = None) -> list[str]:
    """Konflikty UID i GID; członkostwa w grupach gniazd obecnego planu usług nie są tu sprawdzane."""
    stan = stan or accounts.StanSystemu()
    return [p for konto in plan.konta for p in accounts.rozbieznosci_konta(konto, stan)]
