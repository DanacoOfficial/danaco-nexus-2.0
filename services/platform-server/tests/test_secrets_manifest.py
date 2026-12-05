# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/platform-server/tests/test_secrets_manifest.py
# Responsibility:   Implements test_secrets_manifest.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Manifest sekretów: nazwy z rejestru, właściciele i okresy rotacji."""

from __future__ import annotations

from pathlib import Path

import pytest

from platform_server.registry import SRODOWISKA, wczytaj_rejestr
from platform_server.secrets_manifest import (
    KORZEN_SEKRETOW,
    KORZEN_SRODOWISK,
    katalog_sekretow,
    katalog_wspolny,
    klucz_uslugi,
    manifest,
    okres_rotacji,
    wlasciciel_pliku,
    znajdz,
)

REJESTR = wczytaj_rejestr()


def test_manifest_obejmuje_kazda_nazwe_w_kazdym_srodowisku() -> None:
    oczekiwane = sum(len(s["sekrety"]) for s in REJESTR) * len(SRODOWISKA)
    wpisy = list(manifest(REJESTR))
    assert len(wpisy) == oczekiwane
    assert len({(w.srodowisko, w.skladnik, w.nazwa) for w in wpisy}) == oczekiwane


def test_platforma_ma_klucze_wszystkich_klientow_uslugi() -> None:
    nazwy = {w.nazwa for w in manifest(REJESTR, ("produkcja",)) if w.skladnik == "platform"}
    assert {
        "klucz-uslugi.pem",
        "klucz-pipeline-uslugi.pem",
        "klucz-migrations-uslugi.pem",
        "klucz-operator-uslugi.pem",
    } <= nazwy


def test_sciezka_sekretu_ma_ukad_katalogow_srodowiska(tmp_path: Path) -> None:
    sekret = znajdz(REJESTR, "test", "billing", "stripe-secret-key")
    assert sekret is not None
    assert (
        sekret.sciezka(tmp_path) == tmp_path / "test" / "billing" / "secrets" / "stripe-secret-key"
    )
    assert katalog_sekretow(tmp_path, "test", "billing") == sekret.katalog(tmp_path)


def test_sekrety_leza_poza_katalogiem_srodowisk() -> None:
    sekret = znajdz(REJESTR, "przedsionek", "billing", "stripe-secret-key")
    assert sekret is not None
    assert sekret.sciezka() == KORZEN_SEKRETOW / "staging/billing/secrets/stripe-secret-key"
    assert (
        katalog_sekretow(KORZEN_SRODOWISK, "test", "home") == KORZEN_SEKRETOW / "test/home/secrets"
    )
    assert (
        katalog_wspolny(KORZEN_SRODOWISK, "staging") == KORZEN_SEKRETOW / "staging/shared/secrets"
    )
    assert not str(sekret.sciezka()).startswith(str(KORZEN_SRODOWISK))


def test_znajdz_zwraca_none_dla_nazwy_spoza_manifestu() -> None:
    assert znajdz(REJESTR, "produkcja", "billing", "nieznany") is None


@pytest.mark.parametrize(
    ("nazwa", "okres"),
    [
        ("valkey-haslo", 180),
        ("klucz-uslugi.pem", 365),
        ("klucz-operator-uslugi.pem", 365),
        ("qdrant-token", 90),
        ("stripe-secret-key", 365),
        ("stripe-webhook-secret", 365),
        ("stripe-webhook-secret-previous", None),
    ],
)
def test_okres_rotacji(nazwa: str, okres: int | None) -> None:
    assert okres_rotacji(nazwa) == okres


def test_wlascicielem_plikow_jest_root() -> None:
    assert wlasciciel_pliku("dym-konto-free.env") == "root"
    assert wlasciciel_pliku("valkey-haslo") == "root"


def test_klucz_uslugi_rozpoznaje_tylko_klucze_klientow() -> None:
    assert klucz_uslugi("klucz-migrations-uslugi.pem")
    assert not klucz_uslugi("vapid.pem")

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
