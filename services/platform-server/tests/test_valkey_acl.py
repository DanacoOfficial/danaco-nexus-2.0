# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/platform-server/tests/test_valkey_acl.py
# Responsibility:   Implements test_valkey_acl.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Generator `users.acl`: użytkownicy z rejestru, prefiksy, skróty haseł i kontrola `valkey acl`."""

from __future__ import annotations

import hashlib

import pytest

from platform_server.errors import BladSzablonu
from platform_server.registry import wczytaj_rejestr
from platform_server.valkey_acl_check import kontrola_pliku
from platform_server.valkey_users import (
    UZYTKOWNIK_ADMINISTRATORA,
    renderuj_acl,
    skrot_hasla,
    uzytkownicy,
    wpisy_acl,
)

REJESTR = wczytaj_rejestr()
HASLO_ADMINISTRATORA = "a" * 48


def _haslo(uzytkownik) -> str:
    return (uzytkownik.nazwa[-1] * 48) if uzytkownik.nazwa else ""


def _acl(instancja: str) -> str:
    return renderuj_acl(REJESTR, instancja, _haslo, HASLO_ADMINISTRATORA)


def test_produkcja_ma_uzytkownikow_tylko_skladnikow_z_valkey() -> None:
    nazwy = [u.nazwa for u in uzytkownicy(REJESTR, "produkcja")]
    assert len(nazwy) == 23
    assert "nexus_home" in nazwy
    assert not [n for n in nazwy if n.endswith(("_test", "_przedsionek"))]
    assert "nexus_design" not in nazwy


def test_przedsionki_maja_uzytkownikow_test_i_przedsionek() -> None:
    nazwy = [u.nazwa for u in uzytkownicy(REJESTR, "przedsionki")]
    assert len(nazwy) == 46
    assert "nexus_home_test" in nazwy
    assert "nexus_home_przedsionek" in nazwy
    assert "nexus_home" not in nazwy


@pytest.mark.parametrize(
    ("nazwa", "klucze", "kanaly"),
    [
        ("nexus_home", "home:*", "home.*"),
        ("nexus_home_test", "test:home:*", "test.home.*"),
        ("nexus_home_przedsionek", "staging:home:*", "staging.home.*"),
    ],
)
def test_prefiksy_kluczy_i_kanalow_wedlug_srodowiska(nazwa: str, klucze: str, kanaly: str) -> None:
    instancja = "produkcja" if nazwa == "nexus_home" else "przedsionki"
    uzytkownik = next(u for u in uzytkownicy(REJESTR, instancja) if u.nazwa == nazwa)
    assert (uzytkownik.wzorzec_kluczy, uzytkownik.wzorzec_kanalow) == (klucze, kanaly)


def test_plik_ma_wylaczonego_default_i_tylko_skroty_hasel() -> None:
    tekst = _acl("produkcja")
    wpisy = dict(wpisy_acl(tekst))
    assert wpisy["default"] == ["off"]
    assert "a" * 48 not in tekst
    assert f"#{hashlib.sha256(('a' * 48).encode()).hexdigest()}" in wpisy[UZYTKOWNIK_ADMINISTRATORA]
    assert ">" not in tekst
    assert "nopass" not in tekst


def test_uzytkownik_skladnika_ma_prefiks_i_wylaczone_grupy_polecen() -> None:
    reguly = dict(wpisy_acl(_acl("produkcja")))["nexus_billing"]
    assert reguly[reguly.index("resetkeys") + 1] == "~billing:*"
    assert reguly[reguly.index("resetchannels") + 1] == "&billing.*"
    assert reguly[-3:] == ["+@all", "-@admin", "-@dangerous"]


def test_administrator_nie_ma_kluczy_ani_kanalow() -> None:
    reguly = dict(wpisy_acl(_acl("przedsionki")))[UZYTKOWNIK_ADMINISTRATORA]
    assert not [r for r in reguly if r.startswith(("~", "&"))]


def test_zbyt_krotkie_haslo_jest_odrzucone() -> None:
    with pytest.raises(BladSzablonu, match="mniej niż 32"):
        skrot_hasla("krotkie")


def test_nieznana_instancja_jest_odrzucona() -> None:
    with pytest.raises(BladSzablonu, match="nieznana instancja"):
        uzytkownicy(REJESTR, "test")


@pytest.mark.parametrize("instancja", ["produkcja", "przedsionki"])
def test_wyrenderowany_plik_przechodzi_kontrole(instancja: str) -> None:
    assert kontrola_pliku(_acl(instancja), REJESTR, instancja) == []


def _zamien(tekst: str, stare: str, nowe: str) -> str:
    assert stare in tekst
    return tekst.replace(stare, nowe, 1)


@pytest.mark.parametrize(
    ("zmiana", "oczekiwany"),
    [
        (lambda t: _zamien(t, "user default off", "user default on nopass ~* &* +@all"), "default"),
        (lambda t: _zamien(t, "~home:*", "~*"), "nexus_home: użytkownik bez ograniczenia kluczy"),
        (lambda t: _zamien(t, "&home.*", "&*"), "nexus_home: użytkownik bez ograniczenia kanałów"),
        (lambda t: _zamien(t, " -@admin", ""), "nexus_home: polecenia bez wyłączenia"),
        (lambda t: _zamien(t, " on #", " on nopass #"), "bez hasła"),
        (lambda t: t + "user nexus_obcy on #" + "0" * 64 + " ~* +@all\n", "nexus_obcy: użytkownik"),
        (lambda t: t.replace("user nexus_home ", "user nexus_obok ", 1), "nexus_home: brak"),
    ],
)
def test_kontrola_wykrywa_odstepstwa(zmiana, oczekiwany: str) -> None:
    problemy = kontrola_pliku(zmiana(_acl("produkcja")), REJESTR, "produkcja")
    assert any(oczekiwany in p for p in problemy), problemy

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
