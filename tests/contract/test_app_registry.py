# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           tests/contract/test_app_registry.py
# Responsibility:   Implements test_app_registry.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
import copy

import pytest
from contracts_helpers import FIXTURY, KONTRAKTY, wczytaj
from jsonschema import Draft202012Validator
from referencing import Registry, Resource

SCHEMAT = wczytaj(KONTRAKTY / "app-registry.schema.json")
PRZYKLAD = wczytaj(FIXTURY / "app-registry" / "apps.json")
MANIFEST = wczytaj(FIXTURY / "app-registry" / "app.manifest.json")
REJESTR = Registry().with_resource(SCHEMAT["$id"], Resource.from_contents(SCHEMAT))
WALIDATOR_REJESTRU = Draft202012Validator(SCHEMAT)
WALIDATOR_MANIFESTU = Draft202012Validator(
    {"$ref": SCHEMAT["$id"] + "#/$defs/manifest"}, registry=REJESTR
)
BEZ_ADRESU = ("url", "status")


def wpis(identyfikator):
    return next(a for a in copy.deepcopy(PRZYKLAD["apps"]) if a["id"] == identyfikator)


def rejestr_z(wpisy):
    return {**PRZYKLAD, "apps": wpisy}


def manifest_z(**zmiany):
    wynik = copy.deepcopy(MANIFEST)
    for klucz, wartosc in zmiany.items():
        if wartosc is None:
            wynik.pop(klucz)
        else:
            wynik[klucz] = wartosc
    return wynik


def test_schemat_poprawny_i_przyklad_przechodzi():
    Draft202012Validator.check_schema(SCHEMAT)
    WALIDATOR_REJESTRU.validate(PRZYKLAD)


def test_przyklad_ma_20_wpisow_z_jednym_home():
    wpisy = PRZYKLAD["apps"]
    assert len(wpisy) == 20
    assert [a["kind"] for a in wpisy].count("home") == 1
    assert [a["kind"] for a in wpisy].count("free") == 10
    assert [a["kind"] for a in wpisy].count("premium") == 9


def test_przyklad_ma_unikalne_identyfikatory_nazwy_i_kolejnosc():
    wpisy = PRZYKLAD["apps"]
    for pole in ("id", "product_name", "order", "icon"):
        wartosci = [a[pole] for a in wpisy]
        assert len(set(wartosci)) == len(wartosci), pole


def test_przyklad_spojny_z_konwencja_identyfikatora():
    for a in PRZYKLAD["apps"]:
        assert a["icon"] == f"app-{a['id']}"
        assert a["repository"] == f"danaco-nexus-2.0/nexus-{a['id']}"
        assert a["required_scope"] == ("openid" if a["id"] == "home" else f"nexus.{a['id']}")
        assert a["plan"] == ("premium" if a["kind"] == "premium" else "free")


def test_przyklad_z_polem_name_zamiast_product_name_odrzucony():
    zmieniony = wpis("mail")
    zmieniony["name"] = zmieniony.pop("product_name")
    assert not WALIDATOR_REJESTRU.is_valid(rejestr_z([zmieniony]))


def test_manifest_z_polem_name_zamiast_product_name_odrzucony():
    przyklad = copy.deepcopy(MANIFEST)
    przyklad["name"] = przyklad.pop("product_name")
    assert not WALIDATOR_MANIFESTU.is_valid(przyklad)


def test_szablon_manifestu_przechodzi_i_nie_ma_adresu_ani_statusu():
    WALIDATOR_MANIFESTU.validate(MANIFEST)
    assert not set(BEZ_ADRESU) & set(MANIFEST)


@pytest.mark.parametrize("pole", BEZ_ADRESU)
def test_manifest_z_adresem_albo_statusem_odrzucony(pole):
    assert not WALIDATOR_MANIFESTU.is_valid({**MANIFEST, pole: wpis("mail")[pole]})


@pytest.mark.parametrize("pole", BEZ_ADRESU)
def test_wpis_rejestru_bez_adresu_albo_statusu_odrzucony(pole):
    zmieniony = wpis("mail")
    zmieniony.pop(pole)
    assert not WALIDATOR_REJESTRU.is_valid(rejestr_z([zmieniony]))


def test_nazwa_produktu_spoza_zlecenia_odrzucona():
    assert not WALIDATOR_MANIFESTU.is_valid(manifest_z(product_name="Nexus Mail Pro"))


@pytest.mark.parametrize(
    "zmiany",
    [
        {"kind": "premium"},
        {"plan": "premium"},
        {"order": 5},
        {"order": 150},
        {"kind": "home"},
    ],
)
def test_manifest_aplikacji_free_z_niespojnymi_polami_odrzucony(zmiany):
    assert not WALIDATOR_MANIFESTU.is_valid(manifest_z(**zmiany))


def test_usluga_premium_wymaga_planu_premium_i_kolejnosci_200_280():
    agent = wpis("agent")
    assert WALIDATOR_REJESTRU.is_valid(rejestr_z([agent]))
    assert not WALIDATOR_REJESTRU.is_valid(rejestr_z([{**agent, "plan": "free"}]))
    assert not WALIDATOR_REJESTRU.is_valid(rejestr_z([{**agent, "order": 100}]))


def test_home_wymaga_zakresu_openid_i_kolejnosci_0():
    home = wpis("home")
    assert not WALIDATOR_REJESTRU.is_valid(rejestr_z([{**home, "required_scope": "nexus.home"}]))
    assert not WALIDATOR_REJESTRU.is_valid(rejestr_z([{**home, "order": 10}]))


@pytest.mark.parametrize(
    "adres", ["http://mail.danaco-nexus.pl/", "javascript:alert(1)", "https://mail.danaco-nexus.pl"]
)
def test_adres_niepoprawny_odrzucony(adres):
    assert not WALIDATOR_REJESTRU.is_valid(rejestr_z([{**wpis("mail"), "url": adres}]))


def test_ikona_i_repozytorium_poza_konwencja_odrzucone():
    assert not WALIDATOR_MANIFESTU.is_valid(manifest_z(icon="mail"))
    assert not WALIDATOR_MANIFESTU.is_valid(manifest_z(repository="DanacoGroup/mail"))


def test_pole_spoza_schematu_odrzucone():
    assert not WALIDATOR_MANIFESTU.is_valid({**MANIFEST, "color": "#fff"})


def test_zla_suma_zamka_odrzucona_a_poprawna_przechodzi():
    assert not WALIDATOR_REJESTRU.is_valid({**PRZYKLAD, "generated_from_lock": "abc"})
    assert WALIDATOR_REJESTRU.is_valid({**PRZYKLAD, "generated_from_lock": "sha256:" + "a" * 64})


def test_sekcja_native_z_embed_wymaga_obszarow_i_wersji_powloki():
    assert not WALIDATOR_MANIFESTU.is_valid(manifest_z(native={"embed": True}))
    assert WALIDATOR_MANIFESTU.is_valid(manifest_z(native={"embed": False}))
    assert not WALIDATOR_MANIFESTU.is_valid(
        manifest_z(native={"embed": True, "requires": {"auth": 0}, "min_shell_version": "1.2.0"})
    )

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
