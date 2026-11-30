# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
"""Atomowość przestawienia dowiązań i lista poprzednich wersji."""

from __future__ import annotations

import subprocess
import sys
import textwrap
from pathlib import Path

from nexus_releases.symlinks import (
    bez_powtorzen,
    nazwa_wersji,
    poprzednie,
    przestaw,
    zapisz_poprzednie,
)

#: Wersje w kolejności budowy.
WERSJE = [f"2026010{numer}-120000-abc{numer:04d}" for numer in range(1, 9)]


def test_przestaw_tworzy_i_zmienia_dowiazanie(tmp_path: Path) -> None:
    (tmp_path / "a").mkdir()
    (tmp_path / "b").mkdir()
    dowiazanie = tmp_path / "kanal"
    przestaw(dowiazanie, tmp_path / "a")
    assert dowiazanie.resolve() == (tmp_path / "a").resolve()
    przestaw(dowiazanie, tmp_path / "b")
    assert dowiazanie.resolve() == (tmp_path / "b").resolve()
    assert not (tmp_path / ".kanal.nowe").exists()


def test_przerwanie_miedzy_symlink_a_replace_nie_zostawia_braku_dowiazania(
    tmp_path: Path,
) -> None:
    stary, nowy = tmp_path / "stary", tmp_path / "nowy"
    stary.mkdir()
    nowy.mkdir()
    dowiazanie = tmp_path / "kanal"
    przestaw(dowiazanie, stary)
    program = textwrap.dedent(
        """
        import os, sys
        from pathlib import Path
        sys.path.insert(0, sys.argv[1])
        from nexus_releases import symlinks
        # Proces ginie po utworzeniu dowiązania tymczasowego, przed rename(2).
        symlinks.os.replace = lambda *_: os._exit(9)
        symlinks.przestaw(Path(sys.argv[2]), Path(sys.argv[3]))
        """
    )
    korzen_pakietu = str(Path(__file__).resolve().parents[1])
    wynik = subprocess.run(
        [sys.executable, "-c", program, korzen_pakietu, str(dowiazanie), str(nowy)], check=False
    )
    assert wynik.returncode == 9
    assert (tmp_path / ".kanal.nowe").is_symlink()
    assert dowiazanie.resolve() == stary.resolve()
    # Następny przebieg sprząta pozostałość i kończy przestawienie.
    przestaw(dowiazanie, nowy)
    assert dowiazanie.resolve() == nowy.resolve()
    assert not (tmp_path / ".kanal.nowe").exists()


def test_nieudane_przestawienie_usuwa_dowiazanie_tymczasowe(tmp_path: Path) -> None:
    (tmp_path / "cel").mkdir()
    (tmp_path / "zajety").mkdir()
    (tmp_path / "zajety" / "plik").write_text("x")
    try:
        przestaw(tmp_path / "zajety", tmp_path / "cel")
    except OSError:
        pass
    else:
        raise AssertionError("podmiana niepustego katalogu powinna się nie udać")
    assert not (tmp_path / ".zajety.nowe").exists()


def test_nazwa_wersji_dla_kanalu_i_dowiazania_srodowiska(tmp_path: Path) -> None:
    wersja = tmp_path / "versions" / WERSJE[0]
    (wersja / "files").mkdir(parents=True)
    kanal = tmp_path / "kanal"
    srodowisko = tmp_path / "app"
    przestaw(kanal, wersja)
    przestaw(srodowisko, wersja / "files")
    assert nazwa_wersji(kanal) == WERSJE[0]
    assert nazwa_wersji(srodowisko) == WERSJE[0]
    assert nazwa_wersji(tmp_path / "brak") is None
    (tmp_path / "zwykly").mkdir()
    assert nazwa_wersji(tmp_path / "zwykly") is None


def test_bez_powtorzen_zachowuje_kolejnosc_i_pomija_puste() -> None:
    assert bez_powtorzen(["b", None, "a", "b", "", "c", "a"]) == ["b", "a", "c"]


def test_zapisz_poprzednie_ogranicza_do_pieciu_i_usuwa_nadmiar(tmp_path: Path) -> None:
    wersje = tmp_path / "versions"
    for wersja in WERSJE:
        (wersje / wersja).mkdir(parents=True)
    katalog = tmp_path / "previous"
    zapisz_poprzednie(katalog, wersje, WERSJE[:7])
    assert poprzednie(katalog) == WERSJE[:5]
    zapisz_poprzednie(katalog, wersje, [WERSJE[7], WERSJE[6]])
    assert poprzednie(katalog) == [WERSJE[7], WERSJE[6]]
    assert sorted(wpis.name for wpis in katalog.iterdir()) == ["1", "2"]
    assert poprzednie(katalog, od=2) == [WERSJE[6]]
