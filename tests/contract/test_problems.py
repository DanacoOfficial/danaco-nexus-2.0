# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           tests/contract/test_problems.py
# Responsibility:   Implements test_problems.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
import re

from contracts_helpers import KONTRAKTY, wczytaj

OCZEKIWANE = {
    "bad-request": 400,
    "authentication-required": 401,
    "account-inactive": 401,
    "premium-required": 402,
    "insufficient-credits": 402,
    "forbidden": 403,
    "consent-required": 403,
    "not-found": 404,
    "conflict": 409,
    "version-retired": 410,
    "precondition-failed": 412,
    "payload-too-large": 413,
    "unsupported-media-type": 415,
    "validation-failed": 422,
    "idempotency-key-reused": 422,
    "plan-limit-exceeded": 429,
    "too-many-requests": 429,
    "internal-error": 500,
    "service-unavailable": 503,
}


def katalog():
    return wczytaj(KONTRAKTY / "problems.json")


def test_katalog_ma_dokladnie_19_typow_ze_statusami_z_zalacznika_a2():
    typy = {t["type"]: t["status"] for t in katalog()["types"]}
    assert typy == OCZEKIWANE


def test_tytuly_po_polsku_i_unikalne():
    tytuly = [t["title"] for t in katalog()["types"]]
    assert len(set(tytuly)) == 19
    assert all(t.strip() for t in tytuly)


def test_nazwy_typow_sa_kebab_case_bez_znakow_polskich():
    for t in katalog()["types"]:
        assert re.fullmatch(r"[a-z]+(-[a-z]+)*", t["type"])


def test_rozszerzenia_wyliczeniowe_maja_niepuste_wartosci():
    for t in katalog()["types"]:
        for nazwa, opis in t["extensions"].items():
            if "enum" in opis:
                assert opis["enum"] and len(set(opis["enum"])) == len(opis["enum"]), nazwa


def test_typy_otwarte_nie_naleza_do_katalogu():
    nazwy = {t["type"] for t in katalog()["types"]}
    assert not nazwy & {o["type"] for o in katalog()["open_types"]}

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
