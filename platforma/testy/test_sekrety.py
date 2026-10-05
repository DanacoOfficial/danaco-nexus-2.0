"""Zapis sekretów: atomowość, `umask 077`, filtr znaków, zaloz i rotuj bez wypisywania wartości."""

from __future__ import annotations

import io
import os
import stat
from pathlib import Path

import pytest

from serwer import sekrety, sekrety_zapis
from serwer.sekrety_zapis import BladSekretu, sprawdz_wartosc, zapisz_sekret
from uslugi.rejestr import wczytaj_rejestr

REJESTR = wczytaj_rejestr()
WARTOSC = "tajna-wartosc-12345"


@pytest.fixture
def korzen(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    for srodowisko in ("produkcja", "test"):
        for skladnik in ("billing", "platform", "home"):
            (tmp_path / srodowisko / skladnik).mkdir(parents=True)
    monkeypatch.setattr(sekrety_zapis, "ustaw_wlasciciela", lambda deskryptor, konto: None)
    return tmp_path


def tryb(sciezka: Path) -> int:
    return stat.S_IMODE(sciezka.stat().st_mode)


def test_zapis_zaklada_katalog_0700_i_plik_0600_mimo_luznej_umask(
    korzen: Path,
) -> None:
    poprzednia = os.umask(0o022)
    try:
        sciezka = sekrety.zaloz(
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
    sciezka = sekrety.zaloz(REJESTR, korzen, "produkcja", "billing", "stripe-secret-key", "stara")

    def awaria(*_: object) -> None:
        raise OSError("przerwane")

    monkeypatch.setattr(sekrety_zapis.os, "replace", awaria)
    with pytest.raises(OSError, match="przerwane"):
        sekrety.rotuj(REJESTR, korzen, "produkcja", "billing", "stripe-secret-key", "nowa")
    assert sciezka.read_text(encoding="utf-8") == "stara"
    assert [p.name for p in sciezka.parent.iterdir()] == ["stripe-secret-key"]


@pytest.mark.parametrize("znak", ["$", "`", "\\"])
def test_wartosc_ze_znakiem_rozwijanym_przez_powloke_jest_odrzucona(znak: str) -> None:
    with pytest.raises(BladSekretu, match="zabronione znaki"):
        sprawdz_wartosc("valkey-haslo", f"abc{znak}def")


def test_odmowa_nie_zostawia_pliku(korzen: Path) -> None:
    with pytest.raises(BladSekretu):
        sekrety.zaloz(REJESTR, korzen, "produkcja", "billing", "stripe-secret-key", "a$b")
    assert not (korzen / "produkcja" / "billing" / "sekrety" / "stripe-secret-key").exists()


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
    sekrety.zaloz(REJESTR, korzen, "produkcja", "billing", "stripe-secret-key", WARTOSC)
    with pytest.raises(BladSekretu, match="użyj rotuj"):
        sekrety.zaloz(REJESTR, korzen, "produkcja", "billing", "stripe-secret-key", "inna")


def test_rotuj_wymaga_istniejacego_sekretu(korzen: Path) -> None:
    with pytest.raises(BladSekretu, match="użyj zaloz"):
        sekrety.rotuj(REJESTR, korzen, "produkcja", "billing", "stripe-secret-key", WARTOSC)


def test_nazwa_spoza_manifestu_jest_odrzucona(korzen: Path) -> None:
    with pytest.raises(BladSekretu, match="manifeście"):
        sekrety.zaloz(REJESTR, korzen, "produkcja", "billing", "cos-innego", WARTOSC)


def test_rotacja_przenosi_stara_wartosc_do_wersji_poprzedniej(korzen: Path) -> None:
    sekrety.zaloz(REJESTR, korzen, "produkcja", "billing", "stripe-webhook-secret", "stary")
    sekrety.rotuj(REJESTR, korzen, "produkcja", "billing", "stripe-webhook-secret", "nowy")
    katalog = korzen / "produkcja" / "billing" / "sekrety"
    assert (katalog / "stripe-webhook-secret").read_text(encoding="utf-8") == "nowy"
    assert (katalog / "stripe-webhook-secret-previous").read_text(encoding="utf-8") == "stary"
    assert tryb(katalog / "stripe-webhook-secret-previous") == 0o600


def test_brak_katalogu_srodowiska_jest_bledem(tmp_path: Path) -> None:
    with pytest.raises(BladSekretu, match="zainstaluj środowisko"):
        zapisz_sekret(tmp_path / "brak" / "sekrety" / "x", "a", "root")


def test_wlasciciel_jest_ustawiany_wg_manifestu(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    (tmp_path / "produkcja" / "home").mkdir(parents=True)
    konta = []
    monkeypatch.setattr(sekrety_zapis, "ustaw_wlasciciela", lambda d, konto: konta.append(konto))
    sekrety.zaloz(REJESTR, tmp_path, "produkcja", "home", "dym-konto-free.env", "A=1")
    sekrety.zaloz(REJESTR, tmp_path, "produkcja", "home", "valkey-haslo", WARTOSC)
    assert konta == ["nexus-potok", "root"]


def test_zmiana_wlasciciela_bez_roota_jest_bledem(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(sekrety_zapis.os, "geteuid", lambda: 4242)
    with pytest.raises(BladSekretu, match="wymaga uprawnień root"):
        sekrety_zapis.ustaw_wlasciciela(-1, "root")


def test_nieistniejace_konto_jest_bledem() -> None:
    with pytest.raises(BladSekretu, match="nie istnieje"):
        sekrety_zapis.ustaw_wlasciciela(-1, "nexus-konto-ktorego-nie-ma")


def test_polecenie_zaloz_czyta_wartosc_ze_stdin_i_nie_wypisuje_jej(
    korzen: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setattr("sys.stdin", io.StringIO(WARTOSC + "\n"))
    kod = sekrety.main(
        ["--korzen", str(korzen), "zaloz", "billing", "stripe-secret-key", "--srodowisko", "test"]
    )
    wyjscie = capsys.readouterr()
    assert kod == 0
    assert WARTOSC not in wyjscie.out + wyjscie.err
    assert (korzen / "test" / "billing" / "sekrety" / "stripe-secret-key").read_text(
        encoding="utf-8"
    ) == WARTOSC


def test_polecenie_zwraca_2_i_komunikat_przy_zabronionym_znaku(
    korzen: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setattr("sys.stdin", io.StringIO("ab$cd"))
    kod = sekrety.main(["--korzen", str(korzen), "zaloz", "billing", "stripe-secret-key"])
    assert kod == 2
    assert "zabronione znaki $" in capsys.readouterr().err


def test_generuj_zaklada_klucz_es256_i_wypisuje_tylko_publiczny(
    korzen: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    kod = sekrety.main(
        ["--korzen", str(korzen), "zaloz", "platform", "klucz-operator-uslugi.pem", "--generuj"]
    )
    wyjscie = capsys.readouterr().out
    plik = korzen / "produkcja" / "platform" / "sekrety" / "klucz-operator-uslugi.pem"
    assert kod == 0
    assert plik.read_text(encoding="utf-8").startswith("-----BEGIN PRIVATE KEY-----")
    assert tryb(plik) == 0o600
    assert "BEGIN PUBLIC KEY" in wyjscie
    assert "PRIVATE" not in wyjscie


def test_generuj_dotyczy_tylko_kluczy_klientow_uslug(
    korzen: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    kod = sekrety.main(
        ["--korzen", str(korzen), "zaloz", "billing", "stripe-secret-key", "--generuj"]
    )
    assert kod == 2
    assert "kluczy klientów usług" in capsys.readouterr().err
