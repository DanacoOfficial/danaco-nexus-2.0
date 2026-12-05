# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           tests/contract/contracts_helpers.py
# Responsibility:   Implements contracts_helpers.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
import json
from functools import cache
from pathlib import Path

from referencing import Registry, Resource

KORZEN = Path(__file__).resolve().parents[2]
KONTRAKTY = KORZEN / "contracts" / "schemas"
FIXTURY = KORZEN / "contracts" / "fixtures"
ZDARZENIA = KONTRAKTY / "events"


def wczytaj(sciezka: Path):
    return json.loads(sciezka.read_text(encoding="utf-8"))


@cache
def schematy_zdarzen() -> dict[str, dict]:
    return {
        plik.name.removesuffix(".v1.json"): wczytaj(plik)
        for plik in sorted(ZDARZENIA.glob("*.v1.json"))
    }


@cache
def rejestr_schematow() -> Registry:
    rejestr = Registry()
    for plik in ZDARZENIA.glob("*.json"):
        schemat = wczytaj(plik)
        if "$id" in schemat:
            rejestr = rejestr.with_resource(schemat["$id"], Resource.from_contents(schemat))
    return rejestr


def nazwy_wlasciwosci(wezel):
    if isinstance(wezel, dict):
        for klucz, wartosc in wezel.items():
            if klucz == "properties" and isinstance(wartosc, dict):
                yield from wartosc
                for podwezel in wartosc.values():
                    yield from nazwy_wlasciwosci(podwezel)
            else:
                yield from nazwy_wlasciwosci(wartosc)
    elif isinstance(wezel, list):
        for element in wezel:
            yield from nazwy_wlasciwosci(element)


def wyjatek_dotyczy(wyjatek, typ):
    return any(typ == w or (w.endswith("*") and typ.startswith(w[:-1])) for w in wyjatek["types"])

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
