# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
"""Sprzątanie rejestru: ochrona wersji wskazanych i usuwanie przez kosz."""

from __future__ import annotations

import json
import stat
from collections.abc import Callable, Iterator
from pathlib import Path

import pytest

from conftest import WERSJE as Z
from nexus_releases.channels import cofnij, przestaw_kanal
from nexus_releases.errors import BladWydania, BlokadaZajeta
from nexus_releases.lock import Blokada
from nexus_releases.prune import (
    ZMIENNA_POLECENIA_USUWANIA,
    sprzataj,
    usun_wersje,
    wersje_chronione,
    wersje_z_zamka,
)
from nexus_releases.storage import Magazyn
from nexus_releases.symlinks import przestaw
from nexus_releases.version import utwardz
from nexus_releases.versions import lista_wersji


def przygotuj_kanaly(magazyn: Magazyn) -> None:
    """Przedsionek Z[6]; wewnętrzna Z[7] z poprzednimi Z[3], Z[2], Z[1]."""
    for wersja in Z[:7]:
        przestaw_kanal(magazyn, "internal", wersja, czekaj_s=0)
    przestaw_kanal(magazyn, "staging", Z[6], czekaj_s=0)
    cofnij(magazyn, "internal", 1, czekaj_s=0)
    cofnij(magazyn, "internal", 2, czekaj_s=0)
    przestaw_kanal(magazyn, "internal", Z[7], czekaj_s=0)


def usuwacz(usuniete: list[Path]) -> Callable[[Path], None]:
    def usun(sciezka: Path) -> None:
        usuniete.append(sciezka)
        for wpis in sorted(sciezka.rglob("*"), reverse=True):
            if wpis.is_dir():
                wpis.rmdir()
            else:
                wpis.unlink()
        sciezka.rmdir()

    return usun


def test_podglad_nic_nie_usuwa_a_wykonanie_zostawia_wskazane(magazyn: Magazyn) -> None:
    przygotuj_kanaly(magazyn)
    usuniete: list[Path] = []
    plan = sprzataj(magazyn, najnowszych=1, usun=usuwacz(usuniete))
    assert plan == [Z[0], Z[4], Z[5]]
    assert usuniete == [] and lista_wersji(magazyn.wersje) == Z

    sprzataj(magazyn, najnowszych=1, wykonaj=True, usun=usuwacz(usuniete))
    assert lista_wersji(magazyn.wersje) == [Z[1], Z[2], Z[3], Z[6], Z[7]]
    assert usuniete == [magazyn.wersje / Z[0], magazyn.wersje / Z[4], magazyn.wersje / Z[5]]


def test_najnowsze_sa_chronione_nawet_bez_dowiazan(magazyn: Magazyn) -> None:
    assert wersje_chronione(magazyn, najnowszych=3) == set(Z[-3:])
    assert wersje_chronione(magazyn, najnowszych=0) == set()


def test_chroni_wersje_wskazane_przez_srodowisko_i_zamek(magazyn: Magazyn, tmp_path: Path) -> None:
    biezaca = tmp_path / "environments" / "production" / "identity" / "app"
    biezaca.parent.mkdir(parents=True)
    przestaw(biezaca, magazyn.wersje / Z[1] / "files")
    zamek = tmp_path / "components.lock.json"
    zamek.write_text(json.dumps({"components": {"identity": {"version": Z[2]}}}))
    chronione = wersje_chronione(
        magazyn,
        dowiazania_srodowisk=[biezaca, tmp_path / "brak"],
        zamki=[(zamek, "identity"), (zamek, "billing")],
        najnowszych=0,
    )
    assert chronione == {Z[1], Z[2]}


def test_zamek_bez_skladnika_i_uszkodzony(tmp_path: Path) -> None:
    zamek = tmp_path / "zamek.json"
    zamek.write_text("{}")
    assert wersje_z_zamka(zamek, "identity") == set()
    zamek.write_text("{zepsuty")
    with pytest.raises(BladWydania, match="zamek"):
        wersje_z_zamka(zamek, "identity")


def test_sprzatanie_czeka_na_blokade_kanalu(
    magazyn: Magazyn, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("NEXUS_PROMOTION_WAIT_S", "0.2")
    przygotuj_kanaly(magazyn)
    blokada = Blokada(magazyn.sciezka_blokady("internal"), czekaj_s=0)
    with blokada, pytest.raises(BlokadaZajeta):
        sprzataj(magazyn, najnowszych=1, wykonaj=True, usun=lambda _: None)
    assert lista_wersji(magazyn.wersje) == Z


@pytest.fixture
def atrapy(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Iterator[Path]:
    """`sudo` i polecenie kosza jako skrypty zapisujące wywołania; usuwają tylko w tmp_path."""
    katalog = tmp_path / "bin"
    katalog.mkdir()
    dziennik = tmp_path / "wywolania.log"
    sudo = katalog / "sudo"
    sudo.write_text(f'#!/bin/sh\necho "sudo $*" >> {dziennik}\nshift\nexec "$@"\n')
    kosz = katalog / "kosz-rm"
    kosz.write_text(
        f'#!/bin/sh\necho "rm $*" >> {dziennik}\n'
        'for ostatni; do :; done\nchmod -R u+w "$ostatni"\nexec /usr/bin/rm "$@"\n'
    )
    for skrypt in (sudo, kosz):
        skrypt.chmod(0o755)
    monkeypatch.setenv("PATH", f"{katalog}:/usr/bin:/bin")
    monkeypatch.setenv(ZMIENNA_POLECENIA_USUWANIA, str(kosz))
    yield dziennik


def test_zwykla_wersja_idzie_do_kosza_bez_sudo(magazyn: Magazyn, atrapy: Path) -> None:
    cel = magazyn.wersje / Z[0]
    usun_wersje(cel)
    assert not cel.exists()
    wywolania = atrapy.read_text()
    assert f"rm -rf {cel}" in wywolania and "sudo" not in wywolania


def test_utwardzona_wersja_idzie_przez_sudo(magazyn: Magazyn, atrapy: Path) -> None:
    cel = magazyn.wersje / Z[1]
    utwardz(cel)
    assert not stat.S_IMODE(cel.stat().st_mode) & 0o222
    usun_wersje(cel)
    assert not cel.exists()
    assert f"sudo -n {atrapy.parent / 'bin' / 'kosz-rm'} -rf {cel}" in atrapy.read_text()


def test_bledne_usuniecie_to_blad_wydania(
    magazyn: Magazyn, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    nieudane = tmp_path / "nieudane-rm"
    nieudane.write_text("#!/bin/sh\necho brak uprawnien >&2\nexit 3\n")
    nieudane.chmod(0o755)
    monkeypatch.setenv(ZMIENNA_POLECENIA_USUWANIA, str(nieudane))
    with pytest.raises(BladWydania, match="brak uprawnien"):
        usun_wersje(magazyn.wersje / Z[0])
    assert (magazyn.wersje / Z[0]).is_dir()
