# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
"""Plan kont i grup z rejestru składników oraz polecenia dopełniające system."""

from __future__ import annotations

import pytest

from server import accounts
from server.errors import BladBlokady, BladInstalacji
from services.registry import KONTA_ZAJETE, wczytaj_rejestr

GNIAZDA_PRODUKCJI = accounts.GRUPA_GNIAZD["produkcja"]
GNIAZDA_PRZEDSIONKOW = accounts.GRUPA_GNIAZD["przedsionki"]


class StanProbny(accounts.StanSystemu):
    """System z zadanymi kontami (nazwa → UID), grupami (nazwa → GID) i członkostwami."""

    def __init__(
        self,
        konta_: dict[str, int] | None = None,
        grupy: dict[str, int] | None = None,
        czlonkowie: dict[str, set[str]] | None = None,
    ) -> None:
        self.konta_ = konta_ or {}
        self.grupy = grupy or {}
        self._czlonkowie = czlonkowie or {}

    def uid_konta(self, nazwa: str) -> int | None:
        return self.konta_.get(nazwa)

    def konto_o_uid(self, uid: int) -> str | None:
        return next((n for n, u in self.konta_.items() if u == uid), None)

    def gid_grupy(self, nazwa: str) -> int | None:
        return self.grupy.get(nazwa)

    def czlonkowie(self, nazwa: str) -> frozenset[str]:
        return frozenset(self._czlonkowie.get(nazwa, set()))


@pytest.fixture(scope="module")
def plan() -> accounts.PlanKont:
    return accounts.zbuduj_plan(wczytaj_rejestr())


def test_plan_ma_konto_na_kazde_srodowisko_rejestru(plan: accounts.PlanKont) -> None:
    liczba = sum(len(s["srodowiska"]) for s in wczytaj_rejestr())
    assert len(plan.konta) == liczba == 70
    assert len({k.uid for k in plan.konta}) == liczba


def test_plan_nie_dotyka_kont_obecnego_systemu(plan: accounts.PlanKont) -> None:
    assert not {k.nazwa for k in plan.konta} & KONTA_ZAJETE
    assert all(len(k.nazwa) <= accounts.DLUGOSC_NAZWY_KONTA for k in plan.konta)


def test_konta_z_baza_naleza_do_grupy_klastra_swojego_srodowiska(plan: accounts.PlanKont) -> None:
    po_nazwie = {k.nazwa: k for k in plan.konta}
    assert po_nazwie["nexus-home"].grupy == (GNIAZDA_PRODUKCJI,)
    assert po_nazwie["nexus-home-test"].grupy == (GNIAZDA_PRZEDSIONKOW,)
    assert po_nazwie["nexus-home-przedsionek"].grupy == (GNIAZDA_PRZEDSIONKOW,)
    assert po_nazwie["nexus-website"].grupy == ()


def test_plan_ma_trzy_grupy_gniazd_i_grupe_glowna_na_konto(plan: accounts.PlanKont) -> None:
    nazwy = {g.nazwa: g.gid for g in plan.grupy}
    assert set(accounts.GRUPA_GNIAZD.values()) <= set(nazwy)
    assert nazwy["nexus-home"] == 1100
    assert nazwy[GNIAZDA_PRODUKCJI] is None
    assert len(plan.grupy) == 3 + len(plan.konta)


def test_pusty_system_dostaje_grupy_i_konta(plan: accounts.PlanKont) -> None:
    polecenia = accounts.polecenia(plan, StanProbny())
    assert polecenia[0] == ["groupadd", "--system", "danaco-nexus-sockets-production"]
    assert ["groupadd", "--gid", "1200", "nexus-home-test"] in polecenia
    dodanie = next(p for p in polecenia if p[0] == "useradd" and p[-1] == "nexus-home-test")
    assert dodanie == [
        "useradd", "--system", "--uid", "1200", "--gid", "nexus-home-test", "--no-create-home",
        "--home-dir", "/nonexistent", "--shell", "/usr/sbin/nologin",
        "--groups", GNIAZDA_PRZEDSIONKOW, "nexus-home-test",
    ]  # fmt: skip
    assert all("sudo" not in p for p in polecenia)


def test_gotowy_system_nie_dostaje_polecen(plan: accounts.PlanKont) -> None:
    stan = StanProbny(
        {k.nazwa: k.uid for k in plan.konta},
        {g.nazwa: g.gid or 900 for g in plan.grupy},
        {g: {k.nazwa for k in plan.konta if g in k.grupy} for g in accounts.GRUPA_GNIAZD.values()},
    )
    assert accounts.polecenia(plan, stan) == []
    assert accounts.rozbieznosci(plan, stan) == []


def test_istniejace_konto_bez_grupy_dostaje_usermod(plan: accounts.PlanKont) -> None:
    stan = StanProbny({"nexus-home": 1100}, {"nexus-home": 1100})
    polecenia = accounts.polecenia(plan, stan)
    assert ["usermod", "--append", "--groups", GNIAZDA_PRODUKCJI, "nexus-home"] in polecenia
    assert not any(p[0] == "useradd" and p[-1] == "nexus-home" for p in polecenia)


@pytest.mark.parametrize(
    ("stan", "komunikat"),
    [
        (StanProbny({"nexus-home": 4000}), "ma UID 4000, plan wymaga 1100"),
        (StanProbny({"obce-konto": 1100}), "UID 1100 zajęty przez konto obce-konto"),
        (StanProbny(grupy={"nexus-home": 4000}), "ma GID 4000, plan wymaga 1100"),
        (
            StanProbny(czlonkowie={GNIAZDA_PRODUKCJI: {"nexus-one-sync"}}),
            "obcych członków: nexus-one-sync",
        ),
    ],
)
def test_rozbieznosci_zatrzymuja_zastosowanie(
    plan: accounts.PlanKont, stan: StanProbny, komunikat: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    assert any(komunikat in p for p in accounts.rozbieznosci(plan, stan))
    monkeypatch.setattr(
        accounts.subprocess, "run", lambda *a, **k: pytest.fail("wykonano polecenie")
    )
    with pytest.raises(BladInstalacji, match="konta:"):
        accounts.zastosuj(plan, stan)


def test_zastosowanie_wymaga_roota(
    plan: accounts.PlanKont, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(accounts.os, "geteuid", lambda: 1001)
    with pytest.raises(BladInstalacji, match="roota"):
        accounts.zastosuj(plan, StanProbny())


def test_zastosowanie_wykonuje_polecenia_jako_root(
    plan: accounts.PlanKont, monkeypatch: pytest.MonkeyPatch
) -> None:
    wykonane: list[list[str]] = []
    monkeypatch.setattr(accounts.os, "geteuid", lambda: 0)
    monkeypatch.setattr(
        accounts.subprocess, "run", lambda polecenie, check: wykonane.append(polecenie)
    )
    zwrocone = accounts.zastosuj(plan, StanProbny())
    assert wykonane == zwrocone
    assert len(wykonane) == len(plan.grupy) + len(plan.konta)


def test_ci_moze_miec_czlonkow_spoza_planu(plan: accounts.PlanKont) -> None:
    stan = StanProbny(czlonkowie={accounts.GRUPA_GNIAZD["ci"]: {"danaco-nexus-ci"}})
    assert accounts.rozbieznosci(plan, stan) == []


def test_powtorzony_uid_w_rejestrze_jest_odrzucany() -> None:
    rejestr = wczytaj_rejestr()
    rejestr[1]["srodowiska"]["produkcja"]["uid"] = rejestr[0]["srodowiska"]["produkcja"]["uid"]
    with pytest.raises(BladBlokady, match="powtórzony"):
        accounts.zbuduj_plan(rejestr)


def test_konto_zajete_przez_obecny_system_jest_odrzucane() -> None:
    rejestr = wczytaj_rejestr()
    rejestr[0]["srodowiska"]["produkcja"]["konto"] = "danaco-nexus"
    with pytest.raises(BladBlokady, match="zajęte"):
        accounts.zbuduj_plan(rejestr)


def test_stan_systemu_czyta_konta_systemu() -> None:
    stan = accounts.StanSystemu()
    assert stan.uid_konta("root") == 0
    assert stan.konto_o_uid(0) == "root"
    assert stan.gid_grupy("root") == 0
    assert "root" in stan.czlonkowie("root")
    assert stan.uid_konta("nie-ma-takiego-konta-nexus") is None
    assert stan.konto_o_uid(4_000_000_000) is None
    assert stan.gid_grupy("nie-ma-takiej-grupy-nexus") is None
    assert stan.czlonkowie("nie-ma-takiej-grupy-nexus") == frozenset()
