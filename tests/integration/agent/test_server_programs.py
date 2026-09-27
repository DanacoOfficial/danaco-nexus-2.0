"""Przegląd programów serwera: nowy program nie może przejść niezauważony.

Program na dysku bez narzędzia agenta jest dla użytkownika niewidoczny, a nic tego nie
zgłaszało — tak było z muzyką, obrazem i lektorem, które stały na serwerze trzy dni, zanim
użytkownik usłyszał od modelu „nie umiem”. Testy pilnują, że kontrola wypisuje nowości,
pomija programy trybu Kod i milknie po zapisaniu przeglądu.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from nexus import programy_serwera
from nexus.doctor import check_programy_serwera


@pytest.fixture
def rejestr(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    katalog = tmp_path / "rejestr"
    katalog.mkdir()
    program = tmp_path / "program"
    program.write_text("#!/bin/sh\n", encoding="utf-8")
    wpisy = [
        {"polecenie": "danaco-muzyka", "sciezka": str(program), "kategoria": "grafika"},
        {"polecenie": "tekst-sprawdz", "sciezka": str(program), "kategoria": "tresci"},
        {"polecenie": "cargo", "sciezka": str(program), "kategoria": "kod"},
        {"polecenie": "gitleaks", "sciezka": str(program), "kategoria": "bezpieczenstwo"},
        {"polecenie": "usuniety", "sciezka": str(tmp_path / "nie-ma"), "kategoria": "grafika"},
    ]
    (katalog / "media.json").write_text(json.dumps({"dzial": "media", "narzedzia": wpisy}), encoding="utf-8")
    monkeypatch.setattr(programy_serwera, "REJESTR", katalog)
    monkeypatch.setattr(programy_serwera, "PRZEJRZANE", tmp_path / "przejrzane.json")
    return katalog


def test_nowe_programy_pomijaja_tryb_kod_i_wpisy_bez_programu(rejestr: Path) -> None:
    assert programy_serwera.nowe_programy(rejestr) == ["danaco-muzyka", "tekst-sprawdz"]


def test_zapisany_przeglad_ucisza_kontrole(rejestr: Path) -> None:
    assert programy_serwera.zapisz_przeglad(rejestr) == 2
    assert programy_serwera.nowe_programy(rejestr) == []
    assert programy_serwera.stan_przegladu()["przejrzano"]


def test_diagnostyka_wypisuje_nowosci_bez_czerwonego_swiatla(rejestr: Path) -> None:
    wynik = check_programy_serwera()
    assert wynik.ok, "program bez narzędzia niczego nie psuje — kontrola ma mówić, nie blokować"
    assert "2 nowych programów" in wynik.detail and "danaco-muzyka" in wynik.detail


def test_brak_katalogu_serwera_nie_wywraca_diagnostyki(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(programy_serwera, "REJESTR", tmp_path / "nie-ma")
    wynik = check_programy_serwera()
    assert wynik.ok and "niedostępny" in wynik.detail


def test_stan_przegladu_w_repozytorium_jest_czytelny() -> None:
    """Plik stanu jedzie z wydaniem — zepsuty oznaczałby, że każdy program wygląda na nowy."""
    stan = json.loads(programy_serwera.PRZEJRZANE.read_text(encoding="utf-8"))
    assert stan["przejrzano"] and len(stan["polecenia"]) > 100
    assert stan["polecenia"] == sorted(stan["polecenia"])
