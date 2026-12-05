# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/platform-server/tests/billing_secrets/test_webhook_rotation.py
# Responsibility:   Implements test_webhook_rotation.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Rotacja sekretu webhooka i wzorce manifestu składnika."""

from __future__ import annotations

import io
import json
from pathlib import Path

import pytest

from platform_server import secrets, secrets_write
from platform_server.registry import wczytaj_rejestr
from platform_server.secrets_write import BladSekretu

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
    assert secrets.main(["--korzen", str(root), "zaloz", "billing", CURRENT]) == 4
    assert not (root / "production" / "billing" / "secrets" / CURRENT).exists()


def test_niepoprawny_manifest_skladnika_dostaje_kod_2(
    root: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    deploy = root / "production" / "billing" / "app" / "deploy"
    deploy.mkdir(parents=True)
    (deploy / "secrets.json").write_text("{nie json")
    monkeypatch.setattr(secrets, "czy_root", lambda: True)
    monkeypatch.setattr("sys.stdin", io.StringIO(FIRST))
    assert secrets.main(["--korzen", str(root), "zaloz", "billing", CURRENT]) == 2

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
