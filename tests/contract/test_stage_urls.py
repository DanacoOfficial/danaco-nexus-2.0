# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           tests/contract/test_stage_urls.py
# Responsibility:   Implements test_stage_urls.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
import copy
import re

import pytest
from contracts_helpers import FIXTURY, KONTRAKTY, wczytaj
from jsonschema import Draft202012Validator

SCHEMAT = wczytaj(KONTRAKTY / "urls.schema.json")
WALIDATOR = Draft202012Validator(SCHEMAT)
REJESTR = wczytaj(FIXTURY / "app-registry" / "apps.json")
WARIANTY = {
    "subdomains": FIXTURY / "urls" / "urls-subdomains",
    "paths": FIXTURY / "urls" / "urls-paths",
}
ETAPY = ("production", "preview")
IDENTYFIKATORY = [a["id"] for a in REJESTR["apps"]]


def plik(wariant, etap):
    return wczytaj(WARIANTY[wariant] / f"urls.{etap}.json")


def zmieniony(wariant="subdomains", etap="production", **zmiany):
    wynik = copy.deepcopy(plik(wariant, etap))
    wynik.update(zmiany)
    return wynik


def test_schemat_poprawny():
    Draft202012Validator.check_schema(SCHEMAT)


@pytest.mark.parametrize("etap", ETAPY)
@pytest.mark.parametrize("wariant", WARIANTY)
def test_plik_wzorcowy_przechodzi_i_ma_wlasciwy_wariant_i_etap(wariant, etap):
    zawartosc = plik(wariant, etap)
    WALIDATOR.validate(zawartosc)
    assert zawartosc["variant"] == wariant
    assert zawartosc["stage"] == etap


@pytest.mark.parametrize("etap", ETAPY)
@pytest.mark.parametrize("wariant", WARIANTY)
def test_adres_aplikacji_zawiera_jej_identyfikator(wariant, etap):
    for identyfikator, adres in plik(wariant, etap)["apps"].items():
        if wariant == "subdomains":
            assert adres.split("//")[1].split(".")[0] == identyfikator
        else:
            assert adres.rsplit("/", 1)[1] == identyfikator


def test_poddomeny_produkcja_zgodne_z_adresami_rejestru_wzorcowego():
    adresy = plik("subdomains", "production")["apps"]
    for wpis in REJESTR["apps"]:
        assert wpis["url"] == adresy[wpis["id"]] + "/"


def test_przedsionek_ekosystemu_na_hoscie_test():
    for wariant in WARIANTY:
        zawartosc = plik(wariant, "preview")
        assert zawartosc["issuer"] == zawartosc["website"] == "https://test.danaco-nexus.pl"
        assert all("test.danaco-nexus.pl" in adres for adres in zawartosc["apps"].values())


def test_zmiana_wariantu_zmienia_wylacznie_adresy_aplikacji():
    for etap in ETAPY:
        poddomeny, sciezki = plik("subdomains", etap), plik("paths", etap)
        assert poddomeny["issuer"] == sciezki["issuer"]
        assert poddomeny["website"] == sciezki["website"]
        assert poddomeny["hosting"] == sciezki["hosting"]
        assert poddomeny["apps"].keys() == sciezki["apps"].keys()
        assert poddomeny["apps"] != sciezki["apps"]


def test_sciezki_nie_uzywaja_prefiksu_premium():
    for adres in plik("paths", "production")["apps"].values():
        assert not re.search(r"/premium(/|$)", adres)


def test_klucze_wskazane_przez_symbole_migracji_istnieja():
    for wariant in WARIANTY:
        zawartosc = plik(wariant, "production")
        for klucz in ("issuer", "website", "hosting"):
            assert klucz in zawartosc
        assert "builder" in zawartosc["hosting"]
        assert {"home", "ai", "mail", "cloud"} <= zawartosc["apps"].keys()


def test_domena_hostingu_builder_pusta_albo_poprawna():
    assert WALIDATOR.is_valid(zmieniony(hosting={"builder": "przyklad-stron.pl"}))
    assert not WALIDATOR.is_valid(zmieniony(hosting={"builder": "https://przyklad-stron.pl"}))
    assert not WALIDATOR.is_valid(zmieniony(hosting={}))


def test_brak_aplikacji_odrzucony():
    zawartosc = zmieniony()
    del zawartosc["apps"]["wallet"]
    assert not WALIDATOR.is_valid(zawartosc)


def test_nieznana_aplikacja_odrzucona():
    zawartosc = zmieniony()
    zawartosc["apps"]["notes"] = "https://notes.danaco-nexus.pl"
    assert not WALIDATOR.is_valid(zawartosc)


@pytest.mark.parametrize(
    "adres",
    [
        "http://mail.danaco-nexus.pl",
        "https://mail.danaco-nexus.pl/",
        "mail.danaco-nexus.pl",
        "javascript:alert(1)",
    ],
)
def test_niepoprawny_adres_aplikacji_odrzucony(adres):
    zawartosc = zmieniony()
    zawartosc["apps"]["mail"] = adres
    assert not WALIDATOR.is_valid(zawartosc)


def test_adres_wariantu_poddomen_w_pliku_sciezek_odrzucony():
    zawartosc = zmieniony("paths")
    zawartosc["apps"]["mail"] = "https://mail.danaco-nexus.pl"
    assert not WALIDATOR.is_valid(zawartosc)


def test_adres_produkcji_w_pliku_przedsionka_odrzucony():
    zawartosc = zmieniony("subdomains", "preview")
    zawartosc["apps"]["mail"] = "https://mail.danaco-nexus.pl"
    assert not WALIDATOR.is_valid(zawartosc)
    assert not WALIDATOR.is_valid(
        zmieniony("subdomains", "preview", issuer="https://danaco-nexus.pl")
    )


def test_wystawca_inny_niz_domena_ekosystemu_odrzucony():
    assert not WALIDATOR.is_valid(zmieniony(issuer="https://home.danaco-nexus.pl"))
    assert not WALIDATOR.is_valid(zmieniony(website="https://danaco-nexus.pl/witryna"))


def test_nieznany_wariant_i_pole_spoza_schematu_odrzucone():
    assert not WALIDATOR.is_valid(zmieniony(variant="hosts"))
    assert not WALIDATOR.is_valid(zmieniony(extra="x"))

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
