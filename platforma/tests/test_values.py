# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
"""Plik wartości serwera: ten sam plik czytają renderery i powłoka."""

from __future__ import annotations

import stat
import subprocess
from pathlib import Path

import pytest

from paths import WARTOSCI_SERWERA
from services.errors import BladSzablonu
from services.files import czytaj, roznica, zapisz_atomowo
from services.registry import porty_zajete, wczytaj_rejestr, wszystkie_porty
from services.values import wczytaj_wartosci, wczytaj_wiele


@pytest.mark.parametrize(
    "plik", sorted(WARTOSCI_SERWERA.glob("values-*.env")), ids=lambda p: p.name
)
def test_powloka_i_renderer_czytaja_te_same_wartosci(plik: Path) -> None:
    wartosci = wczytaj_wartosci(plik)
    wypisz = f'for n in {" ".join(wartosci)}; do printf "%s=%s\\n" "$n" "${{!n}}"; done'
    skrypt = f'set -euo pipefail; set -a; . "{plik}"; {wypisz}'
    wynik = subprocess.run(["bash", "-c", skrypt], capture_output=True, text=True, check=False)
    assert wynik.returncode == 0, wynik.stderr[-300:]
    assert wynik.stdout.splitlines() == [f"{n}={w}" for n, w in wartosci.items()]


@pytest.mark.parametrize(
    ("tresc", "komunikat"),
    [
        ("A=a b\n", "spoza"),
        ('A="a"\n', "spoza"),
        ("A=$HOME\n", "spoza"),
        ("A=1\nA=2\n", "drugi raz"),
        ("a=1\n", "oczekiwano"),
        ("A\n", "oczekiwano"),
    ],
)
def test_niepoprawny_plik_wartosci(tmp_path: Path, tresc: str, komunikat: str) -> None:
    plik = tmp_path / "zly.env"
    plik.write_text(tresc, encoding="utf-8")
    with pytest.raises(BladSzablonu, match=komunikat):
        wczytaj_wartosci(plik)


def test_komentarze_i_puste_wiersze_sa_pomijane(tmp_path: Path) -> None:
    plik = tmp_path / "wartosci.env"
    plik.write_text("# opis\n\nA=1\n  B=\n", encoding="utf-8")
    assert wczytaj_wartosci(plik) == {"A": "1", "B": ""}


def test_pozniejszy_plik_nadpisuje_wczesniejszy(tmp_path: Path) -> None:
    pierwszy, drugi = tmp_path / "a.env", tmp_path / "b.env"
    pierwszy.write_text("A=1\nB=2\n", encoding="utf-8")
    drugi.write_text("B=3\n", encoding="utf-8")
    assert wczytaj_wiele([pierwszy, drugi]) == {"A": "1", "B": "3"}


def test_zapis_atomowy_ustawia_prawa_i_nie_zostawia_plikow_tymczasowych(tmp_path: Path) -> None:
    cel = tmp_path / "wynik" / "usluga.conf"
    zapisz_atomowo(cel, "a\r\nb\n", 0o640)
    assert czytaj(cel) == "a\r\nb\n"
    assert stat.S_IMODE(cel.stat().st_mode) == 0o640
    assert [p.name for p in cel.parent.iterdir()] == ["usluga.conf"]


def test_nieudany_zapis_nie_zostawia_pliku_tymczasowego(tmp_path: Path) -> None:
    cel = tmp_path / "katalog"
    cel.mkdir()
    with pytest.raises(OSError):
        zapisz_atomowo(cel, "nowy\n", 0o644)
    assert [p.name for p in tmp_path.iterdir()] == ["katalog"]


def test_roznica_jest_pusta_dla_rownych_tresci_i_wskazuje_zmiane() -> None:
    assert list(roznica("a\n", "a\n", "x", "y")) == []
    assert "+b\n" in list(roznica("a\n", "a\nb\n", "x", "y"))


def test_porty_z_plikow_wartosci_nie_naleza_do_nexusa_1_0() -> None:
    zajete = porty_zajete()
    uzyte = {
        (plik.name, klucz): int(wartosc)
        for plik in WARTOSCI_SERWERA.glob("values-*.env")
        for klucz, wartosc in wczytaj_wartosci(plik).items()
        if klucz.endswith("_PORT")
    }
    assert uzyte
    assert not {pozycja: port for pozycja, port in uzyte.items() if port in zajete}


def test_porty_rejestru_skladnikow_nie_naleza_do_nexusa_1_0() -> None:
    zajete = porty_zajete()
    kolizje = {
        skladnik["id"]: sorted(set(wszystkie_porty(skladnik)) & zajete)
        for skladnik in wczytaj_rejestr()
    }
    assert not {id_skladnika: porty for id_skladnika, porty in kolizje.items() if porty}
