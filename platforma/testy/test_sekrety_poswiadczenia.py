"""Wiersze `LoadCredential=` z manifestu sekretów."""

from __future__ import annotations

from pathlib import Path

import pytest

from serwer import sekrety
from serwer.poswiadczenia import nazwy_dla_uslugi, wiersze_load_credential
from serwer.sekrety_manifest import KORZEN_SRODOWISK
from uslugi.rejestr import wczytaj_rejestr

REJESTR = wczytaj_rejestr()
BILLING = next(s for s in REJESTR if s["id_kodu"] == "billing")
HOME = next(s for s in REJESTR if s["id_kodu"] == "home")


def test_billing_dostaje_wszystkie_sekrety_ze_sciezka_srodowiska() -> None:
    wiersze = wiersze_load_credential(BILLING, "test")
    prefiks = f"{KORZEN_SRODOWISK}/test/billing/sekrety"
    assert wiersze[0] == f"LoadCredential=valkey-haslo:{prefiks}/valkey-haslo"
    assert (
        f"LoadCredential=stripe-webhook-secret-previous:{prefiks}/stripe-webhook-secret-previous"
        in wiersze
    )
    assert len(wiersze) == len(BILLING["sekrety"])


def test_pliki_testu_dymnego_nie_trafiaja_do_jednostek_usluzi() -> None:
    assert nazwy_dla_uslugi(HOME) == ["valkey-haslo", "klucz-uslugi.pem"]


def test_nazwy_spoza_manifestu_sa_odrzucone() -> None:
    with pytest.raises(ValueError, match="spoza manifestu: cos"):
        wiersze_load_credential(BILLING, "produkcja", nazwy=["cos"])


def test_wybrane_nazwy_zachowuja_kolejnosc(tmp_path: Path) -> None:
    wiersze = wiersze_load_credential(
        BILLING, "produkcja", tmp_path, ["stripe-secret-key", "valkey-haslo"]
    )
    assert [w.split(":")[0] for w in wiersze] == [
        "LoadCredential=stripe-secret-key",
        "LoadCredential=valkey-haslo",
    ]


def test_polecenie_poswiadczenia_wypisuje_wiersze(capsys: pytest.CaptureFixture[str]) -> None:
    assert sekrety.main(["poswiadczenia", "billing", "--srodowisko", "przedsionek"]) == 0
    wiersze = capsys.readouterr().out.splitlines()
    assert wiersze[0].startswith("LoadCredential=valkey-haslo:")
    assert "/przedsionek/billing/sekrety/" in wiersze[0]


def test_polecenie_poswiadczenia_zna_tylko_skladniki_rejestru(
    capsys: pytest.CaptureFixture[str],
) -> None:
    assert sekrety.main(["poswiadczenia", "nieznany"]) == 2
    assert "nie ma takiego składnika" in capsys.readouterr().err
