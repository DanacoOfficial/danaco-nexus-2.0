# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
"""Kontrola `sekrety`: czerwona przed naprawą na atrapie katalogów, zielona po zapisie."""

from __future__ import annotations

import os
from pathlib import Path

import pytest

from server import secrets, secrets_check, secrets_pipeline, secrets_write
from server.secrets_check import czy_zgodne, sekrety_w_env, sprawdz
from server.secrets_manifest import (
    KLUCZ_PUBLICZNY_PODPISU,
    MIEJSCA_POTOKU,
    SEKRETY_POTOKU,
)
from services.registry import wczytaj_rejestr

REJESTR = [s for s in wczytaj_rejestr() if s["id_kodu"] in {"billing", "home"}]
UID = os.getuid()
DOBA = 86400


@pytest.fixture(autouse=True)
def konta_jak_biezacy_uzytkownik(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(secrets_write, "ustaw_wlasciciela", lambda deskryptor, konto: None)
    monkeypatch.setattr(secrets_check, "_uid", lambda konto: UID)
    monkeypatch.setattr(secrets_pipeline, "_uid_konta", lambda konto: UID)


@pytest.fixture
def korzen(tmp_path: Path) -> Path:
    for skladnik in ("billing", "home"):
        (tmp_path / "production" / skladnik).mkdir(parents=True)
    return tmp_path


def wypelnij(korzen: Path) -> None:
    for skladnik in REJESTR:
        for nazwa in skladnik["sekrety"]:
            if (korzen / "production" / skladnik["id_kodu"] / "secrets" / nazwa).exists():
                continue
            secrets.zaloz(
                REJESTR,
                korzen,
                "produkcja",
                skladnik["id_kodu"],
                nazwa,
                "A=1" if nazwa.endswith(".env") else "wartosc",
            )


def komunikaty(wyniki: list, poziom: str) -> list[str]:
    return [w.komunikat for w in wyniki if w.poziom == poziom]


def test_kontrola_zgodna_po_zalozeniu_wszystkich_nazw(korzen: Path) -> None:
    wypelnij(korzen)
    assert sprawdz(REJESTR, korzen, ["produkcja"]) == []


def test_brak_katalogu_i_plikow_jest_bledem(korzen: Path) -> None:
    bledy = komunikaty(sprawdz(REJESTR, korzen, ["produkcja"], "billing"), "blad")
    assert "produkcja/billing: brak katalogu sekrety/" in bledy
    assert "produkcja/billing/stripe-secret-key: brak pliku" in bledy


def test_brak_jednej_nazwy_z_manifestu_jest_bledem(korzen: Path) -> None:
    wypelnij(korzen)
    (korzen / "production" / "billing" / "secrets" / "stripe-webhook-secret").unlink()
    wyniki = sprawdz(REJESTR, korzen, ["produkcja"])
    assert komunikaty(wyniki, "blad") == ["produkcja/billing/stripe-webhook-secret: brak pliku"]
    assert not czy_zgodne(wyniki)


def test_prawa_inne_niz_0600_i_0700_sa_bledem(korzen: Path) -> None:
    wypelnij(korzen)
    katalog = korzen / "production" / "billing" / "secrets"
    (katalog / "stripe-secret-key").chmod(0o640)
    katalog.chmod(0o750)
    bledy = komunikaty(sprawdz(REJESTR, korzen, ["produkcja"], "billing"), "blad")
    assert any("prawa 0640, wymagane 0600" in b for b in bledy)
    assert any("ma prawa 0750, wymagane 0700" in b for b in bledy)


def test_dowiazanie_zamiast_pliku_jest_bledem(korzen: Path) -> None:
    wypelnij(korzen)
    katalog = korzen / "production" / "billing" / "secrets"
    (katalog / "stripe-secret-key").unlink()
    (katalog / "stripe-secret-key").symlink_to(katalog / "stripe-webhook-secret")
    assert any(
        "nie jest zwykły plik" in b
        for b in komunikaty(sprawdz(REJESTR, korzen, ["produkcja"]), "blad")
    )


def test_inny_wlasciciel_i_pusty_plik_sa_bledem(
    korzen: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    wypelnij(korzen)
    (korzen / "production" / "billing" / "secrets" / "stripe-secret-key").write_text("")
    monkeypatch.setattr(secrets_check, "_uid", lambda konto: UID + 1)
    bledy = komunikaty(sprawdz(REJESTR, korzen, ["produkcja"], "billing"), "blad")
    assert any("właściciel inny niż root" in b for b in bledy)
    assert any("nie należy do root" in b for b in bledy)
    assert any("plik jest pusty" in b for b in bledy)


def test_wiek_ponad_okres_rotacji_to_ostrzezenie_nie_blad(korzen: Path) -> None:
    wypelnij(korzen)
    wyniki = sprawdz(REJESTR, korzen, ["produkcja"], "home", teraz=1e10)
    ostrzezenia = komunikaty(wyniki, "ostrzezenie")
    assert any("valkey-haslo: wiek" in o and "okres rotacji 180" in o for o in ostrzezenia)
    assert czy_zgodne(wyniki)


def test_plik_poza_manifestem_to_ostrzezenie(korzen: Path) -> None:
    wypelnij(korzen)
    (korzen / "production" / "billing" / "secrets" / "cos-obcego").write_text("x")
    ostrzezenia = komunikaty(sprawdz(REJESTR, korzen, ["produkcja"]), "ostrzezenie")
    assert ostrzezenia == ["produkcja/billing/cos-obcego: plik poza manifestem sekretów"]


def test_wartosc_sekretu_w_env_jest_bledem_bez_cytowania_wartosci(korzen: Path) -> None:
    konfiguracja = korzen / "production" / "billing" / "konfiguracja"
    konfiguracja.mkdir()
    (konfiguracja / "produkcja.env").write_text(
        "STRIPE_SECRET_KEY=sk_live_abcdef\nSTRIPE_SECRET_KEY_FILE=stripe-secret-key\n"
        "NEXUS_PORT=9230\nPUSTY_TOKEN=\nSIGNING_KEY_ID=abc\n# TOKEN=x\n",
        encoding="utf-8",
    )
    bledy = list(sekrety_w_env(konfiguracja))
    assert [b.komunikat.split(": ")[1].split(" ")[0] for b in bledy] == ["STRIPE_SECRET_KEY"]
    assert "sk_live_abcdef" not in bledy[0].komunikat


def test_polecenie_sprawdz_wypisuje_ok_i_kod_0(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    pelny = wczytaj_rejestr()
    for skladnik in pelny:
        (tmp_path / "production" / skladnik["id_kodu"]).mkdir(parents=True)
        for nazwa in skladnik["sekrety"]:
            if (tmp_path / "production" / skladnik["id_kodu"] / "secrets" / nazwa).exists():
                continue
            tresc = "A=1" if nazwa.endswith(".env") else "wartosc"
            secrets.zaloz(pelny, tmp_path, "produkcja", skladnik["id_kodu"], nazwa, tresc)
    for miejsce in MIEJSCA_POTOKU.values():
        (tmp_path / miejsce.katalog).mkdir(parents=True, mode=0o700)
    for sekret in SEKRETY_POTOKU:
        tresc = "klucz" if sekret.nazwa.endswith(".key") else "wartosc"
        secrets_pipeline.zaloz(tmp_path, sekret.grupa, sekret.nazwa, tresc)
    publiczny = tmp_path / KLUCZ_PUBLICZNY_PODPISU
    publiczny.write_text("klucz publiczny\n", encoding="utf-8")
    publiczny.chmod(0o644)
    assert secrets.main(["--korzen", str(tmp_path), "sprawdz"]) == 0
    assert capsys.readouterr().out.strip() == "OK"


def test_polecenie_sprawdz_zwraca_1_przy_bledzie(
    korzen: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert secrets.main(["--korzen", str(korzen), "sprawdz", "billing"]) == 1
    wyjscie = capsys.readouterr().out.splitlines()
    assert wyjscie[0].startswith("BŁĄD produkcja/billing")
    assert wyjscie[-1] == "NIEZGODNE"
