# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
"""Rotacja sekretu webhooka, wzorce manifestu składnika i restart po zapisie."""

from __future__ import annotations

import io
import json
import subprocess
from collections.abc import Sequence
from pathlib import Path

import pytest

from server import secrets, secrets_write
from server.secrets_restart import RestartFailedError, restart_component
from server.secrets_write import BladSekretu
from services.registry import wczytaj_rejestr

REGISTRY = wczytaj_rejestr()
BILLING = next(c for c in REGISTRY if c["id_kodu"] == "billing")
FIRST = "whsec_" + "A1b2C3d4E5f6G7h8"
SECOND = "whsec_" + "Q1w2E3r4T5y6U7i8"
CURRENT = "stripe-webhook-secret"
PREVIOUS = "stripe-webhook-secret-previous"


@pytest.fixture
def root(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    (tmp_path / "production" / "billing").mkdir(parents=True)
    monkeypatch.setattr(secrets_write, "ustaw_wlasciciela", lambda descriptor, account: None)
    return tmp_path


def read(root: Path, name: str) -> str:
    return (root / "production" / "billing" / "secrets" / name).read_text()


def test_zalozenie_tworzy_poprzedni_z_ta_sama_wartoscia_dla_jednostki(root: Path) -> None:
    secrets.zaloz(REGISTRY, root, "produkcja", "billing", CURRENT, FIRST)
    assert read(root, PREVIOUS) == FIRST


def test_rotacja_przenosi_stary_sekret_do_poprzedniego(root: Path) -> None:
    secrets.zaloz(REGISTRY, root, "produkcja", "billing", CURRENT, FIRST)
    secrets.rotuj(REGISTRY, root, "produkcja", "billing", CURRENT, SECOND)
    assert (read(root, CURRENT), read(root, PREVIOUS)) == (SECOND, FIRST)


def test_usun_wyrownuje_poprzedni_z_biezacym(root: Path) -> None:
    secrets.zaloz(REGISTRY, root, "produkcja", "billing", CURRENT, FIRST)
    secrets.rotuj(REGISTRY, root, "produkcja", "billing", CURRENT, SECOND)
    secrets.usun(REGISTRY, root, "produkcja", "billing", PREVIOUS)
    assert read(root, PREVIOUS) == SECOND


def test_usun_dotyczy_tylko_poprzednich_wartosci(root: Path) -> None:
    secrets.zaloz(REGISTRY, root, "produkcja", "billing", CURRENT, FIRST)
    with pytest.raises(BladSekretu, match="tylko poprzednią"):
        secrets.usun(REGISTRY, root, "produkcja", "billing", CURRENT)


def test_wartosc_niezgodna_ze_wzorcem_manifestu_dostaje_kod_4(
    root: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    deploy = root / "production" / "billing" / "app" / "deploy"
    deploy.mkdir(parents=True)
    (deploy / "secrets.json").write_text(
        json.dumps({"secrets": [{"name": CURRENT, "pattern": "^whsec_[A-Za-z0-9]{16,}$"}]})
    )
    monkeypatch.setattr(secrets, "czy_root", lambda: True)
    monkeypatch.setattr("sys.stdin", io.StringIO("sk_test_nie_ten_rodzaj"))
    assert secrets.main(["--korzen", str(root), "zaloz", "billing", CURRENT, "--bez-restartu"]) == 4
    assert not (root / "production" / "billing" / "secrets" / CURRENT).exists()


def test_niepoprawny_manifest_skladnika_dostaje_kod_2(
    root: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    deploy = root / "production" / "billing" / "app" / "deploy"
    deploy.mkdir(parents=True)
    (deploy / "secrets.json").write_text("{nie json")
    monkeypatch.setattr(secrets, "czy_root", lambda: True)
    monkeypatch.setattr("sys.stdin", io.StringIO(FIRST))
    assert secrets.main(["--korzen", str(root), "zaloz", "billing", CURRENT, "--bez-restartu"]) == 2


def completed(command: Sequence[str], code: int = 0) -> subprocess.CompletedProcess[str]:
    return subprocess.CompletedProcess(command, code, "", "")


def test_restart_czeka_na_gotowosc_i_zwraca_target() -> None:
    answers = iter([False, False, True])
    urls: list[str] = []

    def ready(url: str) -> bool:
        urls.append(url)
        return next(answers)

    target = restart_component(
        BILLING, "produkcja", run=completed, ready=ready, sleep=lambda seconds: None
    )
    assert target == "danaco-nexus-2-billing.target"
    assert urls[0] == "http://127.0.0.1:9230/health/ready"
    assert len(urls) == 3


def test_restart_przedsionka_uzywa_targetu_i_portu_przedsionka() -> None:
    seen: list[Sequence[str]] = []

    def run(command: Sequence[str]) -> subprocess.CompletedProcess[str]:
        seen.append(command)
        return completed(command)

    target = restart_component(BILLING, "przedsionek", run=run, ready=lambda url: "9235" in url)
    assert target == "danaco-nexus-2-billing-staging.target"
    assert seen[0][-1] == target


def test_brak_gotowosci_po_restarcie_jest_bledem_kodu_5() -> None:
    with pytest.raises(RestartFailedError) as error:
        restart_component(
            BILLING, "produkcja", run=completed, ready=lambda url: False, sleep=lambda s: None
        )
    assert error.value.exit_code == 5


def test_nieudany_restart_bez_odmowy_uprawnien_jest_bledem_kodu_5() -> None:
    with pytest.raises(RestartFailedError):
        restart_component(BILLING, "test", run=lambda command: completed(command, 1))
