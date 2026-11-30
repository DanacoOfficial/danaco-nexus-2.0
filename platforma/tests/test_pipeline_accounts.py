# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
"""Konta potoku, sudoers i tabela nftables runnerów (krok „Konta potoku, runnerów i rejestru pakietów, sudoers, sieć”)."""

from __future__ import annotations

import shutil
import stat
from pathlib import Path

import pytest

from server import accounts, install
from server.errors import BladBlokady, BladInstalacji
from server.pipeline import network, pipeline_accounts, sudoers
from tests.test_accounts import StanProbny

OCZEKIWANE_UID = {
    "danaco-nexus-ci": 1400,
    "danaco-nexus-releases": 1401,
    "danaco-nexus-build": 1402,
    "danaco-nexus-pipeline": 1403,
    "danaco-nexus-npm": 1404,
    "danaco-nexus-postgres-ci": 1405,
}
GNIAZDA_USLUG = {accounts.GRUPA_GNIAZD["produkcja"], accounts.GRUPA_GNIAZD["przedsionki"]}


@pytest.fixture(scope="module")
def potok() -> pipeline_accounts.KontaPotoku:
    return pipeline_accounts.zbuduj_konta_potoku()


def test_konta_maja_uid_z_planu(potok: pipeline_accounts.KontaPotoku) -> None:
    assert {k.nazwa: k.uid for k in potok.plan.konta} == OCZEKIWANE_UID


def test_runnery_to_trzy_konta_bez_grup_gniazd_uslug(potok: pipeline_accounts.KontaPotoku) -> None:
    assert potok.runnery == ("danaco-nexus-ci", "danaco-nexus-releases", "danaco-nexus-build")
    for konto in potok.plan.konta:
        assert not set(konto.grupy) & GNIAZDA_USLUG


def test_skrzynka_przyjec_tylko_dla_wydan_budowy_i_potoku(
    potok: pipeline_accounts.KontaPotoku,
) -> None:
    czlonkowie = {k.nazwa for k in potok.plan.konta if "danaco-nexus-intake" in k.grupy}
    assert czlonkowie == {"danaco-nexus-releases", "danaco-nexus-build", "danaco-nexus-pipeline"}
    odczyt = {k.nazwa for k in potok.plan.konta if "danaco-nexus-releases-read" in k.grupy}
    assert odczyt == {"danaco-nexus-ci", "danaco-nexus-releases", "danaco-nexus-build", "danaco-nexus-pipeline"}


def test_plan_tworzy_grupy_wspolne_przed_kontami(potok: pipeline_accounts.KontaPotoku) -> None:
    polecenia = accounts.polecenia(potok.plan, StanProbny())
    nazwy = [p[-1] for p in polecenia if p[0] == "groupadd"]
    assert nazwy[:3] == ["danaco-nexus-intake", "danaco-nexus-releases-read", accounts.GRUPA_GNIAZD["ci"]]
    pierwszy_useradd = next(i for i, p in enumerate(polecenia) if p[0] == "useradd")
    assert all(p[0] == "groupadd" for p in polecenia[:pierwszy_useradd])
    assert (
        "/danaco-nexus/danaco-projects/danaco-nexus-2.0/environments/pipeline/runners/ci"
        in polecenia[pierwszy_useradd]
    )


def test_plan_idempotentny_gdy_system_ma_juz_konta(potok: pipeline_accounts.KontaPotoku) -> None:
    grupy = {g.nazwa: g.gid or 900 for g in potok.plan.grupy}
    czlonkowie = {g: {k.nazwa for k in potok.plan.konta if g in k.grupy} for g in grupy}
    stan = StanProbny(dict(OCZEKIWANE_UID), grupy, czlonkowie)
    assert accounts.polecenia(potok.plan, stan) == []
    assert pipeline_accounts.rozbieznosci(potok.plan, stan) == []


def test_rozbieznosc_uid_zajetego_przez_inne_konto(potok: pipeline_accounts.KontaPotoku) -> None:
    stan = StanProbny({"obce": 1403})
    assert pipeline_accounts.rozbieznosci(potok.plan, stan) == ["UID 1403 zajęty przez konto obce"]
    with pytest.raises(BladInstalacji):
        accounts.zastosuj(potok.plan, stan, pipeline_accounts.rozbieznosci)


def _opis_z_zmiana(**zmiany: object) -> dict:
    opis = pipeline_accounts.wczytaj_opis()
    opis["konta"][0].update(zmiany)
    return opis


@pytest.mark.parametrize(
    "zmiany",
    [
        {"uid": 1500},
        {"nazwa": "danaco-nexus"},
        {"grupy": [accounts.GRUPA_GNIAZD["produkcja"]]},
        {"grupy": ["nieznana-grupa"]},
        {"uid": 1401},
    ],
)
def test_bledny_opis_kont_jest_odrzucany(zmiany: dict) -> None:
    with pytest.raises(BladBlokady):
        pipeline_accounts.zbuduj_konta_potoku(_opis_z_zmiana(**zmiany))


def test_konto_z_uid_konta_uslugi_nie_przechodzi() -> None:
    uid_uslugi = accounts.zbuduj_plan(pipeline_accounts.wczytaj_rejestr()).konta[0].uid
    with pytest.raises(BladBlokady):
        pipeline_accounts.zbuduj_konta_potoku(_opis_z_zmiana(uid=uid_uslugi))


def test_sudoers_ma_cztery_polecenia_i_jedno_konto() -> None:
    tresc = sudoers.renderuj_sudoers()
    assert tresc.count("NOPASSWD") == 1
    assert "danaco-nexus-pipeline ALL=(root) NOPASSWD: POLECENIA_POTOKU" in tresc
    assert "Defaults!POLECENIA_POTOKU env_reset, !setenv" in tresc
    for polecenie in sudoers.POLECENIA:
        assert polecenie in tresc
    assert len(sudoers.POLECENIA) == 4


@pytest.mark.skipif(shutil.which("visudo") is None, reason="brak visudo")
def test_sudoers_przechodzi_visudo_a_bledny_nie() -> None:
    sudoers.sprawdz_skladnie(sudoers.renderuj_sudoers())
    with pytest.raises(BladInstalacji):
        sudoers.sprawdz_skladnie("danaco-nexus-pipeline ALL=(root NOPASSWD ???\n")


def test_zainstaluj_sudoers_zapisuje_0440_i_nie_zmienia_drugi_raz(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(sudoers, "sprawdz_skladnie", lambda tresc: None)
    assert sudoers.zainstaluj(tmp_path) is True
    cel = tmp_path / sudoers.PLIK_SUDOERS
    assert stat.S_IMODE(cel.stat().st_mode) == 0o440
    assert sudoers.zainstaluj(tmp_path) is False


def test_zainstaluj_sudoers_nie_zapisuje_przy_bledzie_skladni(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    def odrzuc(tresc: str) -> None:
        raise BladInstalacji("składnia")

    monkeypatch.setattr(sudoers, "sprawdz_skladnie", odrzuc)
    with pytest.raises(BladInstalacji):
        sudoers.zainstaluj(tmp_path)
    assert not (tmp_path / sudoers.PLIK_SUDOERS).exists()


def test_tabela_nft_odrzuca_porty_uslug_tylko_dla_runnerow(
    potok: pipeline_accounts.KontaPotoku,
) -> None:
    tresc = network.renderuj_nft(potok.runnery)
    assert 'meta skuid { "danaco-nexus-ci", "danaco-nexus-releases", "danaco-nexus-build" }' in tresc
    assert "danaco-nexus-pipeline" not in tresc.replace("nexus-pipeline-", "")
    for port in ("5433", "5434", "5436", "6335-6356", "8000-8999", "9180", "9200-13999"):
        assert port in tresc
    assert "4873" not in tresc and "4874" not in tresc
    assert "flush ruleset" not in tresc
    assert tresc.index("delete table") < tresc.index("chain output")


def test_jednostka_sieci_laduje_i_usuwa_tylko_wlasna_tabele(tmp_path: Path) -> None:
    tresc = network.renderuj_jednostke(tmp_path)
    assert f"ExecStart=/usr/sbin/nft --file {tmp_path / network.PLIK_NFT}" in tresc
    assert f"ExecStop=/usr/sbin/nft delete table inet {network.TABELA}" in tresc


def test_zainstaluj_siec_zapisuje_dwa_pliki_i_jest_idempotentne(tmp_path: Path) -> None:
    runnery = ("danaco-nexus-ci",)
    assert len(network.zainstaluj(runnery, tmp_path)) == 2
    assert network.zainstaluj(runnery, tmp_path) == []


def test_polecenie_potok_bez_wykonaj_wypisuje_plan(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setattr(accounts, "StanSystemu", StanProbny)
    assert install.main(["potok"]) == 0
    wyjscie = capsys.readouterr().out
    assert "useradd --system --uid 1405" in wyjscie
    assert "bez --wykonaj nic nie zmieniono" in wyjscie


def test_polecenie_potok_z_wykonaj_wymaga_roota(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setattr("os.geteuid", lambda: 1000)
    assert install.main(["potok", "--wykonaj"]) == 1
    assert "wymaga uprawnień roota" in capsys.readouterr().err


def test_konto_klastra_ci_nalezy_do_grupy_gniazd_ci(potok: pipeline_accounts.KontaPotoku) -> None:
    konto = next(k for k in potok.plan.konta if k.nazwa == "danaco-nexus-postgres-ci")
    assert konto.grupy == (accounts.GRUPA_GNIAZD["ci"],)
