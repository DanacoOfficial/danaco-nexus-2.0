# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
"""Miejsca klucza podpisu i tokenów potoku: katalogi, zapis, kontrola i polecenie `secrets`."""

from __future__ import annotations

import io
import os
import pwd
import stat
import time
from pathlib import Path

import pytest

from server import secrets, secrets_check, secrets_pipeline, secrets_write
from server.secrets_manifest import KLUCZ_PUBLICZNY_PODPISU
from server.secrets_write import BladSekretu

UID = os.getuid()
DOBA = 86400
WARTOSC = "wartosc-testowa-123"
KLUCZ = "-----BEGIN ENCRYPTED SIGSTORE PRIVATE KEY-----\nQUJD\n-----END ENCRYPTED SIGSTORE PRIVATE KEY-----\n"


@pytest.fixture(autouse=True)
def konta_jak_biezacy_uzytkownik(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(secrets_write, "ustaw_wlasciciela", lambda deskryptor, konto: None)
    monkeypatch.setattr(secrets_check, "_uid", lambda konto: UID)
    monkeypatch.setattr(secrets_pipeline, "_uid_konta", lambda konto: UID)
    monkeypatch.setattr(secrets, "czy_root", lambda: True)


@pytest.fixture
def korzen(tmp_path: Path) -> Path:
    for miejsce in secrets_pipeline.MIEJSCA_POTOKU.values():
        (tmp_path / miejsce.katalog).mkdir(parents=True, mode=0o700)
    return tmp_path


def wypelnij(korzen: Path) -> None:
    for sekret in secrets_pipeline.SEKRETY_POTOKU:
        tresc = KLUCZ if sekret.nazwa.endswith(".key") else WARTOSC
        secrets_pipeline.zaloz(korzen, sekret.grupa, sekret.nazwa, tresc)
    publiczny = korzen / KLUCZ_PUBLICZNY_PODPISU
    publiczny.write_text("klucz publiczny\n", encoding="utf-8")
    publiczny.chmod(0o644)


def komunikaty(wyniki: list, poziom: str) -> list[str]:
    return [w.komunikat for w in wyniki if w.poziom == poziom]


def test_manifest_zawiera_pliki_z_planu() -> None:
    nazwy = {(s.grupa, s.nazwa) for s in secrets_pipeline.SEKRETY_POTOKU}
    assert nazwy == {
        ("pipeline", "release-signing.key"),
        ("pipeline", "release-signing.password"),
        ("pipeline", "npm-publish.token"),
    }
    assert secrets_pipeline.MIEJSCA_POTOKU["releases"].katalog == "runners/release-secrets"


def test_zalozenie_zapisuje_plik_0600_i_klucz_wielowierszowy(korzen: Path) -> None:
    sciezka = secrets_pipeline.zaloz(korzen, "pipeline", "release-signing.key", KLUCZ)
    assert stat.S_IMODE(sciezka.stat().st_mode) == 0o600
    assert sciezka.read_text(encoding="utf-8") == KLUCZ


def test_zalozenie_istniejacego_i_nieznanej_nazwy_jest_odrzucone(korzen: Path) -> None:
    secrets_pipeline.zaloz(korzen, "pipeline", "npm-publish.token", WARTOSC)
    with pytest.raises(BladSekretu, match="użyj rotuj"):
        secrets_pipeline.zaloz(korzen, "pipeline", "npm-publish.token", WARTOSC)
    with pytest.raises(BladSekretu, match="nie ma w manifeście"):
        secrets_pipeline.zaloz(korzen, "pipeline", "inny-plik", WARTOSC)


def test_rotacja_wymaga_istniejacego_pliku(korzen: Path) -> None:
    with pytest.raises(BladSekretu, match="użyj zaloz"):
        secrets_pipeline.rotuj(korzen, "pipeline", "npm-publish.token", WARTOSC)
    secrets_pipeline.zaloz(korzen, "pipeline", "npm-publish.token", WARTOSC)
    sciezka = secrets_pipeline.rotuj(korzen, "pipeline", "npm-publish.token", "nowa-wartosc")
    assert sciezka.read_text(encoding="utf-8") == "nowa-wartosc"


def test_kontrola_zgodna_po_zalozeniu_wszystkich_nazw(korzen: Path) -> None:
    wypelnij(korzen)
    assert secrets_pipeline.sprawdz(korzen) == []


def test_kontrola_zglasza_brak_plikow_i_katalogu(tmp_path: Path) -> None:
    bledy = komunikaty(secrets_pipeline.sprawdz(tmp_path), "blad")
    assert "pipeline: brak katalogu sekrety/" in bledy
    bledy = komunikaty(secrets_pipeline.sprawdz(tmp_path.parent / "brak"), "blad")
    assert "releases: brak katalogu sekrety/" in bledy


def test_kontrola_zglasza_brak_pliku_prawa_i_pusty_plik(korzen: Path) -> None:
    wypelnij(korzen)
    katalog = korzen / "pipeline/secrets"
    (katalog / "release-signing.password").unlink()
    (katalog / "release-signing.key").chmod(0o644)
    (katalog / "npm-publish.token").write_text("", encoding="utf-8")
    (katalog / "npm-publish.token").chmod(0o600)
    bledy = komunikaty(secrets_pipeline.sprawdz(korzen, "pipeline"), "blad")
    assert "pipeline/release-signing.password: brak pliku" in bledy
    assert "pipeline/release-signing.key: prawa 0644, wymagane 0600" in bledy
    assert "pipeline/npm-publish.token: plik jest pusty" in bledy


def test_kontrola_ostrzega_o_wieku_tokenu_i_nadmiarowym_pliku(korzen: Path) -> None:
    wypelnij(korzen)
    token = korzen / "pipeline/secrets/npm-publish.token"
    stary = time.time() - 181 * DOBA
    os.utime(token, (stary, stary))
    (korzen / "pipeline/secrets/obcy").write_text("x", encoding="utf-8")
    wyniki = secrets_pipeline.sprawdz(korzen)
    ostrzezenia = komunikaty(wyniki, "ostrzezenie")
    assert "pipeline/npm-publish.token: wiek 181 dni przekracza okres rotacji 180" in ostrzezenia
    assert "pipeline/obcy: plik poza manifestem sekretów" in ostrzezenia
    assert komunikaty(wyniki, "blad") == []


def test_kontrola_sprawdza_pliki_w_katalogu_kluczy_klientow(korzen: Path) -> None:
    klucz = korzen / "runners/release-secrets/android.jks"
    klucz.write_text("x", encoding="utf-8")
    klucz.chmod(0o640)
    bledy = komunikaty(secrets_pipeline.sprawdz(korzen, "releases"), "blad")
    assert bledy == ["releases/android.jks: prawa 0640, wymagane 0600"]


def test_kontrola_zglasza_zle_prawa_katalogu(korzen: Path) -> None:
    (korzen / "pipeline/secrets").chmod(0o755)
    bledy = komunikaty(secrets_pipeline.sprawdz(korzen, "pipeline"), "blad")
    assert "pipeline: katalog sekrety/ ma prawa 0755, wymagane 0700" in bledy


def test_przygotowanie_katalogow_wymaga_roota(tmp_path: Path) -> None:
    if os.geteuid() == 0:
        pytest.skip("test dotyczy konta bez uprawnień root")
    with pytest.raises(BladSekretu, match="wymaga uprawnień root"):
        secrets_pipeline.przygotuj_katalogi(tmp_path)


def test_przygotowanie_katalogow_zaklada_je_z_prawami_i_jest_idempotentne(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    konto = pwd.getpwuid(UID)
    monkeypatch.setattr(secrets_pipeline.os, "geteuid", lambda: 0)
    monkeypatch.setattr(secrets_pipeline.os, "chown", lambda sciezka, uid, gid: None)
    monkeypatch.setattr(secrets_pipeline, "_konto", lambda nazwa: konto)
    pierwsze = secrets_pipeline.przygotuj_katalogi(tmp_path)
    assert len(pierwsze) == len(secrets_pipeline.KATALOGI_POTOKU)
    assert stat.S_IMODE((tmp_path / "pipeline").stat().st_mode) == 0o700
    assert stat.S_IMODE((tmp_path / "runners/release-secrets").stat().st_mode) == 0o700
    assert stat.S_IMODE((tmp_path / "runners").stat().st_mode) == 0o700
    assert secrets_pipeline.przygotuj_katalogi(tmp_path) == []


def test_przygotowanie_katalogow_odmawia_bez_korzenia(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(secrets_pipeline.os, "geteuid", lambda: 0)
    with pytest.raises(BladSekretu, match="brak katalogu"):
        secrets_pipeline.przygotuj_katalogi(tmp_path / "brak")


def test_nieistniejace_konto_jest_bledem_uzytkowym() -> None:
    with pytest.raises(BladSekretu, match="install accounts"):
        secrets_pipeline._konto("nexus-nie-ma-takiego-konta")


def test_polecenie_zaloz_czyta_wartosc_ze_standardowego_wejscia(
    korzen: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setattr("sys.stdin", io.StringIO(WARTOSC))
    kod = secrets.main(["--korzen", str(korzen), "zaloz", "pipeline", "npm-publish.token"])
    assert kod == 0
    wyjscie = capsys.readouterr().out
    assert "ZAPISANO" in wyjscie
    assert WARTOSC not in wyjscie
    assert (korzen / "pipeline/secrets/npm-publish.token").read_text() == WARTOSC


def test_polecenie_odrzuca_generuj_i_nieznana_nazwe_potoku(
    korzen: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr("sys.stdin", io.StringIO(WARTOSC))
    argumenty = ["--korzen", str(korzen)]
    assert secrets.main([*argumenty, "zaloz", "pipeline", "npm-publish.token", "--generuj"]) == 2
    assert secrets.main([*argumenty, "zaloz", "pipeline", "obca-nazwa"]) == 2


def test_polecenie_sprawdz_potok_zwraca_kod_wedlug_stanu(
    korzen: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    argumenty = ["--korzen", str(korzen), "sprawdz", "pipeline"]
    assert secrets.main(argumenty) == 1
    assert capsys.readouterr().out.splitlines()[-1] == "NIEZGODNE"
    wypelnij(korzen)
    assert secrets.main(argumenty) == 0
    assert capsys.readouterr().out.strip() == "OK"


def test_polecenie_przygotuj_potok_wypisuje_ustawione_katalogi(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setattr(secrets_pipeline.os, "geteuid", lambda: 0)
    monkeypatch.setattr(secrets_pipeline.os, "chown", lambda sciezka, uid, gid: None)
    monkeypatch.setattr(secrets_pipeline, "_konto", lambda nazwa: pwd.getpwuid(UID))
    assert secrets.main(["--korzen", str(tmp_path), "przygotuj-pipeline"]) == 0
    wyjscie = capsys.readouterr().out.splitlines()
    assert f"USTAWIONO {tmp_path / 'pipeline/secrets'}" in wyjscie
    assert wyjscie[-1] == "OK"


def test_kontrola_nie_wymaga_tokenu_npm_do_czasu_jego_wystawienia(korzen: Path) -> None:
    wypelnij(korzen)
    (korzen / "pipeline/secrets/npm-publish.token").unlink()
    assert secrets_pipeline.sprawdz(korzen) == []


def test_kontrola_zglasza_brak_i_zle_prawa_klucza_publicznego(korzen: Path) -> None:
    wypelnij(korzen)
    publiczny = korzen / KLUCZ_PUBLICZNY_PODPISU
    publiczny.chmod(0o600)
    assert komunikaty(secrets_pipeline.sprawdz(korzen, "pipeline"), "blad") == [
        "pipeline/release-signing.pub: prawa 0600, wymagane 0644"
    ]
    publiczny.unlink()
    assert komunikaty(secrets_pipeline.sprawdz(korzen, "pipeline"), "blad") == [
        "pipeline/release-signing.pub: brak pliku klucza publicznego"
    ]
