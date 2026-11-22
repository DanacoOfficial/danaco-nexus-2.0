# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
"""Kontrola cykliczna: wersje wskazane kanałami zgodne z manifestem, bajt po bajcie."""

from __future__ import annotations

from pathlib import Path

import pytest

from conftest import BRAKUJACA, zbuduj_ekosystem, zbuduj_wersje
from conftest import WERSJE as Z
from nexus_releases.channels import przestaw_kanal
from nexus_releases.release_integrity import (
    NAZWA_ZAMKA,
    ZAKRES_EKOSYSTEMU,
    check_registry,
    check_store,
)
from nexus_releases.storage import Magazyn, magazyn_skladnika
from nexus_releases.version import NAZWA_MANIFESTU, utwardz, zapisz_manifest


def problemy(magazyn: Magazyn) -> dict[str, str | None]:
    return {wynik.version: wynik.problem for wynik in check_store(magazyn, "apps/identity")}


def test_zgodne_wersje_z_kanalow_daja_zielony_wynik(rejestr: Magazyn) -> None:
    wyniki = check_store(rejestr, "apps/identity")
    assert [wynik.version for wynik in wyniki] == Z[:3]
    assert all(wynik.ok for wynik in wyniki)
    assert wyniki[2].channels == ("staging", "internal")
    assert wyniki[0].channels == ("internal-previous/2",)


def test_wersje_bez_kanalu_nie_sa_sprawdzane(rejestr: Magazyn) -> None:
    assert Z[5] not in problemy(rejestr)


@pytest.mark.parametrize("wersja", [Z[2], Z[0]], ids=["biezaca", "poprzednia"])
def test_zmiana_bajtu_w_wersji_z_kanalu_daje_blad(rejestr: Magazyn, wersja: str) -> None:
    plik = rejestr.wersje / wersja / "files" / "app.py"
    plik.chmod(0o644)
    dane = bytearray(plik.read_bytes())
    dane[0] ^= 1
    plik.write_bytes(bytes(dane))
    wyniki = problemy(rejestr)
    assert "zmienione ['app.py']" in (wyniki[wersja] or "")
    assert [w for w, problem in wyniki.items() if problem] == [wersja]


def test_nadmiarowy_i_brakujacy_plik_to_blad(rejestr: Magazyn) -> None:
    (rejestr.wersje / Z[2] / "files" / "nowy.py").write_text("x")
    (rejestr.wersje / Z[1] / "files" / "app.py").unlink()
    wyniki = problemy(rejestr)
    assert "nadmiarowe ['nowy.py']" in (wyniki[Z[2]] or "")
    assert "brakuje ['app.py']" in (wyniki[Z[1]] or "")


def test_podmiana_manifestu_wykryta_suma_z_manifestu_wydania(rejestr: Magazyn) -> None:
    korzen = rejestr.wersje / Z[2]
    plik = korzen / "files" / "app.py"
    plik.write_text("zlosliwy kod\n")
    zapisz_manifest(korzen / "files", korzen / NAZWA_MANIFESTU)
    assert "Suma" in (problemy(rejestr)[Z[2]] or "")


def test_wersja_bez_sumy_w_manifescie_wydania_jest_sprawdzana_samym_manifestem(
    magazyn: Magazyn,
) -> None:
    zbuduj_wersje(magazyn, Z[0], z_suma=False)
    przestaw_kanal(magazyn, "internal", Z[0], czekaj_s=0)
    assert problemy(magazyn) == {Z[0]: None}


def test_brak_manifestu_katalogu_plikow_i_wersji(rejestr: Magazyn) -> None:
    (rejestr.wersje / Z[2] / NAZWA_MANIFESTU).unlink()
    (rejestr.wersje / Z[1] / NAZWA_MANIFESTU).rename(rejestr.wersje / Z[1] / "inny")
    for plik in (rejestr.wersje / Z[0] / "files").iterdir():
        plik.unlink()
    (rejestr.wersje / Z[0] / "files").rmdir()
    wyniki = problemy(rejestr)
    assert wyniki[Z[2]] == f"brak {NAZWA_MANIFESTU}"
    assert wyniki[Z[1]] == f"brak {NAZWA_MANIFESTU}"
    assert wyniki[Z[0]] == "brak katalogu files"


def test_kanal_wskazujacy_nieistniejaca_wersje(rejestr: Magazyn) -> None:
    rejestr.kanal("staging").unlink()
    rejestr.kanal("staging").symlink_to(rejestr.wersje / BRAKUJACA)
    assert problemy(rejestr)[BRAKUJACA] == "wersji wskazanej przez kanał nie ma w rejestrze"


def test_uszkodzony_manifest_wydania_to_blad_wersji(rejestr: Magazyn) -> None:
    (rejestr.wersje / Z[2] / "manifest.json").write_text("{zepsuty")
    assert "nie jest poprawnym JSON" in (problemy(rejestr)[Z[2]] or "")


def test_wersja_utwardzona_bez_prawa_zapisu_jest_czytana(rejestr: Magazyn) -> None:
    for wersja in Z[:3]:
        utwardz(rejestr.wersje / wersja)
    assert all(wynik.ok for wynik in check_store(rejestr, "apps/identity"))


def test_ekosystem_wymaga_poprawnego_zamka(tmp_path: Path) -> None:
    rejestr, blokady = tmp_path / "releases", tmp_path / "locks"
    magazyn = zbuduj_ekosystem(rejestr, blokady, Z[0], {"components": {}})
    assert [w.problem for w in check_store(magazyn, ZAKRES_EKOSYSTEMU)] == [None]

    (magazyn.wersje / Z[0] / NAZWA_ZAMKA).write_text("{zepsuty")
    assert "nie do odczytu" in (check_store(magazyn, ZAKRES_EKOSYSTEMU)[0].problem or "")
    (magazyn.wersje / Z[0] / NAZWA_ZAMKA).write_text("[]")
    assert "bez sekcji components" in (check_store(magazyn, ZAKRES_EKOSYSTEMU)[0].problem or "")
    (magazyn.wersje / Z[0] / NAZWA_ZAMKA).unlink()
    assert check_store(magazyn, ZAKRES_EKOSYSTEMU)[0].problem == f"brak {NAZWA_ZAMKA}"


def test_ekosystem_wskazujacy_brakujaca_wersje(tmp_path: Path) -> None:
    magazyn = zbuduj_ekosystem(tmp_path / "r", tmp_path / "b", Z[0], {"components": {}})
    magazyn.kanal("production").unlink()
    magazyn.kanal("production").symlink_to(magazyn.wersje / BRAKUJACA)
    assert "nie ma w rejestrze" in (check_store(magazyn, ZAKRES_EKOSYSTEMU)[0].problem or "")


def test_rejestr_laczy_skladniki_i_ekosystem(tmp_path: Path) -> None:
    rejestr, blokady = tmp_path / "releases", tmp_path / "locks"
    for identyfikator in ("billing", "identity"):
        magazyn = magazyn_skladnika(rejestr, identyfikator, blokady)
        zbuduj_wersje(magazyn, Z[0])
        przestaw_kanal(magazyn, "internal", Z[0], czekaj_s=0)
    (rejestr / "apps" / "Zly_Katalog").mkdir()
    (rejestr / "apps" / "plik.txt").write_text("x")
    zbuduj_ekosystem(rejestr, blokady, Z[1], {"components": {}})
    wyniki = check_registry(rejestr, blokady)
    assert [(w.scope, w.version) for w in wyniki] == [
        ("apps/billing", Z[0]),
        ("apps/identity", Z[0]),
        (ZAKRES_EKOSYSTEMU, Z[1]),
    ]
    assert all(w.ok for w in wyniki)
    assert check_registry(tmp_path / "pusty", blokady) == []
