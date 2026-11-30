# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
"""Przeniesienie plików z `produkcja/konfiguracja` na atrapie katalogów, bez dotykania serwera."""

from __future__ import annotations

from pathlib import Path

import pytest

from server import secrets, secrets_migrate, secrets_write
from server.secrets_write import BladSekretu
from services.registry import wczytaj_rejestr

REJESTR = wczytaj_rejestr()
WARTOSC = "wart$osc-z-dolarem"


@pytest.fixture
def uklad(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> tuple[Path, Path]:
    monkeypatch.setattr(secrets_write, "ustaw_wlasciciela", lambda deskryptor, konto: None)
    korzen = tmp_path / "srodowiska"
    for skladnik in ("cloud", "one", "identity", "billing"):
        (korzen / "production" / skladnik).mkdir(parents=True)
    zrodlo = tmp_path / "konfiguracja"
    zrodlo.mkdir()
    for nazwa in ("chmura-token", "nexus-one-sync-sekret", "stripe-klucz", "google-api-key"):
        (zrodlo / nazwa).write_text(WARTOSC, encoding="utf-8")
    return korzen, zrodlo


def test_plan_niczego_nie_zapisuje_ani_nie_kasuje(uklad: tuple[Path, Path]) -> None:
    korzen, zrodlo = uklad
    kroki = secrets_migrate.przenies(REJESTR, zrodlo, korzen, "produkcja", wykonaj=False)
    assert {k.zrodlo.name: k.wynik for k in kroki}["chmura-token"] == "plan"
    assert len(list(zrodlo.iterdir())) == 4
    assert not (korzen / "production" / "cloud" / "secrets").exists()


def test_wykonanie_zapisuje_w_miejscach_manifestu_i_kasuje_zrodlo(
    uklad: tuple[Path, Path],
) -> None:
    korzen, zrodlo = uklad
    secrets_migrate.przenies(REJESTR, zrodlo, korzen, "produkcja", wykonaj=True)
    for skladnik, nazwa in [
        ("cloud", "chmura-token"),
        ("one", "sync-sekret"),
        ("identity", "one-sync-sekret"),
        ("billing", "stripe-secret-key"),
    ]:
        plik = korzen / "production" / skladnik / "secrets" / nazwa
        assert plik.read_text(encoding="utf-8") == WARTOSC
        assert plik.stat().st_mode & 0o777 == 0o600
    assert sorted(p.name for p in zrodlo.iterdir()) == ["google-api-key"]


def test_plik_bez_miejsca_w_manifescie_zostaje_i_jest_zgloszony(uklad: tuple[Path, Path]) -> None:
    korzen, zrodlo = uklad
    kroki = secrets_migrate.przenies(REJESTR, zrodlo, korzen, "produkcja", wykonaj=True)
    wynik = {k.zrodlo.name: k.wynik for k in kroki}
    assert wynik["google-api-key"] == "pominieto: brak miejsca w manifeście"
    assert (zrodlo / "google-api-key").read_text(encoding="utf-8") == WARTOSC


def test_dowiazanie_w_zrodle_jest_pomijane(uklad: tuple[Path, Path]) -> None:
    korzen, zrodlo = uklad
    (zrodlo / "chmura-token").unlink()
    (zrodlo / "chmura-token").symlink_to(zrodlo / "stripe-klucz")
    kroki = secrets_migrate.przenies(REJESTR, zrodlo, korzen, "produkcja", wykonaj=True)
    assert {k.zrodlo.name: k.wynik for k in kroki}[
        "chmura-token"
    ] == "pominieto: to nie jest zwykły plik"
    assert (zrodlo / "chmura-token").is_symlink()


def test_rozbiezna_wartosc_po_zapisie_zostawia_zrodlo(
    uklad: tuple[Path, Path], monkeypatch: pytest.MonkeyPatch
) -> None:
    korzen, zrodlo = uklad
    monkeypatch.setattr(secrets_migrate, "_skrot", lambda sciezka: str(sciezka))
    with pytest.raises(BladSekretu, match="źródło zostaje"):
        secrets_migrate.przenies(REJESTR, zrodlo, korzen, "produkcja", wykonaj=True)
    assert (zrodlo / "chmura-token").exists()


def test_polecenie_wypisuje_plan_bez_wartosci(
    uklad: tuple[Path, Path], capsys: pytest.CaptureFixture[str]
) -> None:
    korzen, zrodlo = uklad
    kod = secrets.main(["--korzen", str(korzen), "przenies", "--zrodlo", str(zrodlo)])
    wyjscie = capsys.readouterr().out
    assert kod == 0
    assert "PLAN stripe-klucz -> produkcja/billing/stripe-secret-key" in wyjscie
    assert "wart$osc" not in wyjscie
