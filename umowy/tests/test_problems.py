# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
import re

from contracts_helpers import KONTRAKTY, wczytaj

OCZEKIWANE = {
    "nieprawidlowe-zadanie": 400,
    "wymagane-logowanie": 401,
    "konto-nieaktywne": 401,
    "wymagany-premium": 402,
    "brak-kredytow": 402,
    "brak-uprawnien": 403,
    "wymagana-zgoda": 403,
    "nie-znaleziono": 404,
    "konflikt": 409,
    "wersja-wycofana": 410,
    "warunek-niespelniony": 412,
    "za-duze": 413,
    "typ-nieobslugiwany": 415,
    "walidacja": 422,
    "klucz-idempotencji-uzyty": 422,
    "limit-planu": 429,
    "zbyt-wiele-zadan": 429,
    "blad-wewnetrzny": 500,
    "usluga-niedostepna": 503,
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
