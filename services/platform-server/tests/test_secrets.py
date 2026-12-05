# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/platform-server/tests/test_secrets.py
# Responsibility:   Implements test_secrets.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Zapis sekretów: atomowość, `umask 077`, filtr znaków, zaloz i rotuj bez wypisywania wartości."""

from __future__ import annotations

import io
import os
import stat
from pathlib import Path

import pytest

from platform_server import secrets, secrets_write
from platform_server.registry import wczytaj_rejestr
from platform_server.secrets_manifest import KATALOG_SRODOWISKA
from platform_server.secrets_write import BladSekretu, sprawdz_wartosc, zapisz_sekret

REJESTR = wczytaj_rejestr()
WARTOSC = "tajna-wartosc-12345"


@pytest.fixture
def korzen(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    for srodowisko in ("produkcja", "test"):
        for skladnik in ("billing", "platform", "home"):
            (tmp_path / KATALOG_SRODOWISKA[srodowisko] / skladnik).mkdir(parents=True)
    monkeypatch.setattr(secrets_write, "ustaw_wlasciciela", lambda deskryptor, konto: None)
    monkeypatch.setattr(secrets, "czy_root", lambda: True)
    return tmp_path


def tryb(sciezka: Path) -> int:
    return stat.S_IMODE(sciezka.stat().st_mode)


def test_zapis_zaklada_katalog_0700_i_plik_0600_mimo_luznej_umask(
    korzen: Path,
) -> None:
    poprzednia = os.umask(0o022)
    try:
        sciezka = secrets.zaloz(
            REJESTR, korzen, "produkcja", "billing", "stripe-secret-key", WARTOSC
        )
    finally:
        os.umask(poprzednia)
    assert tryb(sciezka) == 0o600
    assert tryb(sciezka.parent) == 0o700
    assert sciezka.read_text(encoding="utf-8") == WARTOSC


def test_zapis_przerwany_przed_podmiana_zostawia_stary_plik_i_nie_zostawia_tymczasowych(
    korzen: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    sciezka = secrets.zaloz(REJESTR, korzen, "produkcja", "billing", "stripe-secret-key", "stara")

    def awaria(*_: object) -> None:
        raise OSError("przerwane")

    monkeypatch.setattr(secrets_write.os, "replace", awaria)
    with pytest.raises(OSError, match="przerwane"):
        secrets.rotuj(REJESTR, korzen, "produkcja", "billing", "stripe-secret-key", "nowa")
    assert sciezka.read_text(encoding="utf-8") == "stara"
    assert [p.name for p in sciezka.parent.iterdir()] == ["stripe-secret-key"]


@pytest.mark.parametrize("znak", ["$", "`", "\\"])
def test_wartosc_ze_znakiem_rozwijanym_przez_powloke_jest_odrzucona(znak: str) -> None:
    with pytest.raises(BladSekretu, match="zabronione znaki"):
        sprawdz_wartosc("valkey-haslo", f"abc{znak}def")


def test_odmowa_nie_zostawia_pliku(korzen: Path) -> None:
    with pytest.raises(BladSekretu):
        secrets.zaloz(REJESTR, korzen, "produkcja", "billing", "stripe-secret-key", "a$b")
    assert not (korzen / "production" / "billing" / "secrets" / "stripe-secret-key").exists()


@pytest.mark.parametrize(
    ("nazwa", "wartosc", "komunikat"),
    [
        ("valkey-haslo", "", "pusta"),
        ("valkey-haslo", "  \n", "pusta"),
        ("valkey-haslo", "a\nb", "jeden wiersz"),
        ("valkey-haslo", "a\x07b", "sterujące"),
    ],
)
def test_wartosc_niepoprawna(nazwa: str, wartosc: str, komunikat: str) -> None:
    with pytest.raises(BladSekretu, match=komunikat):
        sprawdz_wartosc(nazwa, wartosc)


def test_koncowy_nowy_wiersz_jest_usuwany_a_plik_pem_i_env_zachowuja_wiersze() -> None:
    assert sprawdz_wartosc("valkey-haslo", "abc\n") == "abc"
    assert sprawdz_wartosc("klucz-uslugi.pem", "a\nb") == "a\nb\n"
    assert sprawdz_wartosc("dym-konto-free.env", "A=1\nB=2") == "A=1\nB=2\n"


def test_zaloz_nie_nadpisuje_istniejacego_sekretu(korzen: Path) -> None:
    secrets.zaloz(REJESTR, korzen, "produkcja", "billing", "stripe-secret-key", WARTOSC)
    with pytest.raises(BladSekretu, match="użyj rotuj"):
        secrets.zaloz(REJESTR, korzen, "produkcja", "billing", "stripe-secret-key", "inna")


def test_rotuj_wymaga_istniejacego_sekretu(korzen: Path) -> None:
    with pytest.raises(BladSekretu, match="użyj zaloz"):
        secrets.rotuj(REJESTR, korzen, "produkcja", "billing", "stripe-secret-key", WARTOSC)


def test_nazwa_spoza_manifestu_jest_odrzucona(korzen: Path) -> None:
    with pytest.raises(BladSekretu, match="manifeście"):
        secrets.zaloz(REJESTR, korzen, "produkcja", "billing", "cos-innego", WARTOSC)


def test_rotacja_przenosi_stara_wartosc_do_wersji_poprzedniej(korzen: Path) -> None:
    secrets.zaloz(REJESTR, korzen, "produkcja", "billing", "stripe-webhook-secret", "stary")
    secrets.rotuj(REJESTR, korzen, "produkcja", "billing", "stripe-webhook-secret", "nowy")
    katalog = korzen / "production" / "billing" / "secrets"
    assert (katalog / "stripe-webhook-secret").read_text(encoding="utf-8") == "nowy"
    assert (katalog / "stripe-webhook-secret-previous").read_text(encoding="utf-8") == "stary"
    assert tryb(katalog / "stripe-webhook-secret-previous") == 0o600


def test_brak_katalogu_srodowiska_jest_bledem(tmp_path: Path) -> None:
    with pytest.raises(BladSekretu, match="zainstaluj środowisko"):
        zapisz_sekret(tmp_path / "brak" / "secrets" / "x", "a", "root")


def test_wlasciciel_jest_ustawiany_na_roota(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    (tmp_path / "production" / "home").mkdir(parents=True)
    konta = []
    monkeypatch.setattr(secrets_write, "ustaw_wlasciciela", lambda d, konto: konta.append(konto))
    secrets.zaloz(REJESTR, tmp_path, "produkcja", "home", "dym-konto-free.env", "A=1")
    secrets.zaloz(REJESTR, tmp_path, "produkcja", "home", "valkey-haslo", WARTOSC)
    assert konta == ["root", "root"]


def test_zmiana_wlasciciela_bez_roota_jest_bledem(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(secrets_write.os, "geteuid", lambda: 4242)
    with pytest.raises(BladSekretu, match="wymaga uprawnień root"):
        secrets_write.ustaw_wlasciciela(-1, "root")


def test_nieistniejace_konto_jest_bledem() -> None:
    with pytest.raises(BladSekretu, match="nie istnieje"):
        secrets_write.ustaw_wlasciciela(-1, "nexus-konto-ktorego-nie-ma")


def test_polecenie_zaloz_czyta_wartosc_ze_stdin_i_nie_wypisuje_jej(
    korzen: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setattr("sys.stdin", io.StringIO(WARTOSC + "\n"))
    kod = secrets.main(
        [
            "--korzen",
            str(korzen),
            "zaloz",
            "billing",
            "stripe-secret-key",
            "--srodowisko",
            "test",
        ]
    )
    wyjscie = capsys.readouterr()
    assert kod == 0
    assert WARTOSC not in wyjscie.out + wyjscie.err
    assert (korzen / "test" / "billing" / "secrets" / "stripe-secret-key").read_text(
        encoding="utf-8"
    ) == WARTOSC


def test_polecenie_zwraca_4_i_komunikat_przy_zabronionym_znaku(
    korzen: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setattr("sys.stdin", io.StringIO("ab$cd"))
    kod = secrets.main(["--korzen", str(korzen), "zaloz", "billing", "stripe-secret-key"])
    assert kod == 4
    assert "zabronione znaki $" in capsys.readouterr().err


def test_generuj_zaklada_klucz_es256_i_wypisuje_tylko_publiczny(
    korzen: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    kod = secrets.main(
        [
            "--korzen",
            str(korzen),
            "zaloz",
            "platform",
            "klucz-operator-uslugi.pem",
            "--generuj",
        ]
    )
    wyjscie = capsys.readouterr().out
    plik = korzen / "production" / "platform" / "secrets" / "klucz-operator-uslugi.pem"
    assert kod == 0
    assert plik.read_text(encoding="utf-8").startswith("-----BEGIN PRIVATE KEY-----")
    assert tryb(plik) == 0o600
    assert "BEGIN PUBLIC KEY" in wyjscie
    assert "PRIVATE" not in wyjscie


def test_generuj_dotyczy_tylko_kluczy_klientow_uslug(
    korzen: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    kod = secrets.main(
        ["--korzen", str(korzen), "zaloz", "billing", "stripe-secret-key", "--generuj"]
    )
    assert kod == 2
    assert "kluczy klientów usług" in capsys.readouterr().err

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
