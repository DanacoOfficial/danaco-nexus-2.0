# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           tests/contract/test_routes.py
# Responsibility:   Implements test_routes.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
from contracts_helpers import KONTRAKTY, wczytaj

TRASY = wczytaj(KONTRAKTY / "routes.json")
SKLADNIKI = TRASY["components"]
BEZ_PROCESU = {"design": 4, "website": 5, "migracja": 6}


def test_dwadziescia_trzy_skladniki_z_http_i_trzy_bloki_zarezerwowane():
    assert len(SKLADNIKI) == 23
    assert {b["id"]: b["n"] for b in TRASY["reserved_blocks"]} == BEZ_PROCESU


def test_prefiks_to_api_id_i_id_unikalne():
    identyfikatory = [s["id"] for s in SKLADNIKI]
    assert len(set(identyfikatory)) == len(identyfikatory)
    for s in SKLADNIKI:
        assert s["prefix"] == f"/api/{s['id']}/"


def test_porty_wynikaja_z_wzoru_zalacznika_a12():
    for s in SKLADNIKI:
        n = s["n"]
        assert s["environments"] == {
            "produkcja": {"http": 9200 + 10 * n, "internal": 9201 + 10 * n},
            "przedsionek": {"http": 9205 + 10 * n, "internal": 9206 + 10 * n},
            "test": {"http": 9207 + 10 * n, "internal": 9208 + 10 * n},
        }


def test_porty_unikalne_i_poza_zajetymi_zakresami():
    porty = [
        p
        for s in SKLADNIKI
        for srodowisko in s["environments"].values()
        for p in srodowisko.values()
    ]
    assert len(set(porty)) == len(porty)
    assert not any(8930 <= p <= 8999 or p == 9180 for p in porty)
    for blok in TRASY["reserved_blocks"]:
        poczatek, koniec = (int(x) for x in blok["range"].split("-"))
        assert not any(poczatek <= p <= koniec for p in porty)


def test_warstwa_premium_to_dokladnie_dziewiec_skladnikow_od_n_17():
    premium = {s["id"] for s in SKLADNIKI if s["layer"] == "premium"}
    assert premium == {
        "agent",
        "ai",
        "memory",
        "workspace",
        "builder",
        "studio",
        "video",
        "audio",
        "agents",
    }
    assert all(s["n"] >= 17 for s in SKLADNIKI if s["layer"] == "premium")


def test_hosty_to_poddomeny_id_poza_panelem_platformy():
    for s in SKLADNIKI:
        assert s["host"] == (None if s["id"] == "platform" else f"{s['id']}.danaco-nexus.pl")

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
