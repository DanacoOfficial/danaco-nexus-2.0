# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
"""Sekrety Stripe składnika billing: wymagania wobec `server.secrets` z audytu 06 (naprawa `deploy/zapisz-stripe.sh`)."""

from __future__ import annotations

import io
import json
import os
import stat
import subprocess
from collections.abc import Sequence
from pathlib import Path

import pytest

from server import secrets, secrets_write
from server.secrets_restart import restart_component

KEY = "rk_test_" + "a1B2c3D4e5F6g7H8"
WEBHOOK = "whsec_" + "Z9y8X7w6V5u4T3s2"
MANIFEST = {
    "component": "billing",
    "secrets": [
        {"name": "stripe-secret-key", "pattern": "^(sk|rk)_(live|test)_[A-Za-z0-9]{16,}$"},
        {"name": "stripe-webhook-secret", "pattern": "^whsec_[A-Za-z0-9]{16,}$"},
        {"name": "stripe-webhook-secret-previous", "pattern": "^whsec_[A-Za-z0-9]{16,}$"},
    ],
}


@pytest.fixture
def root(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    component = tmp_path / "production" / "billing"
    (component / "app" / "deploy").mkdir(parents=True)
    (component / "app" / "deploy" / "secrets.json").write_text(json.dumps(MANIFEST))
    monkeypatch.setattr(secrets, "czy_root", lambda: True)
    monkeypatch.setattr(secrets_write, "ustaw_wlasciciela", lambda descriptor, account: None)
    return tmp_path


def create(root: Path, name: str = "stripe-secret-key", *extra: str) -> int:
    return secrets.main(["--korzen", str(root), "zaloz", "billing", name, "--bez-restartu", *extra])


def feed(monkeypatch: pytest.MonkeyPatch, value: str) -> None:
    monkeypatch.setattr("sys.stdin", io.StringIO(value))


def secret_path(root: Path, name: str = "stripe-secret-key") -> Path:
    return root / "production" / "billing" / "secrets" / name


def test_zapis_przy_luznej_umask_daje_plik_0600_i_katalog_0700(
    root: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    feed(monkeypatch, KEY)
    previous = os.umask(0o000)
    try:
        assert create(root) == 0
    finally:
        os.umask(previous)
    assert stat.S_IMODE(secret_path(root).stat().st_mode) == 0o600
    assert stat.S_IMODE(secret_path(root).parent.stat().st_mode) == 0o700


def test_konto_inne_niz_root_dostaje_kod_2_i_nic_nie_zapisuje(
    root: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setattr(secrets, "czy_root", lambda: False)
    feed(monkeypatch, KEY)
    assert create(root) == 2
    assert "root" in capsys.readouterr().err
    assert not secret_path(root).exists()


def test_dowiazanie_w_miejscu_pliku_jest_podmieniane_a_cel_zostaje(
    root: Path, monkeypatch: pytest.MonkeyPatch, tmp_path_factory: pytest.TempPathFactory
) -> None:
    target = tmp_path_factory.mktemp("cel") / "cel.txt"
    target.write_text("zawartosc celu")
    secret_path(root).parent.mkdir(mode=0o700)
    secret_path(root).symlink_to(target)
    feed(monkeypatch, KEY)
    assert (
        secrets.main(
            ["--korzen", str(root), "rotuj", "billing", "stripe-secret-key", "--bez-restartu"]
        )
        == 0
    )
    assert not secret_path(root).is_symlink()
    assert secret_path(root).read_text() == KEY
    assert target.read_text() == "zawartosc celu"


@pytest.mark.parametrize("character", ["$", "`", "\\", '"'])
def test_wartosc_ze_znakiem_rozwijanym_dostaje_kod_4_bez_zapisu(
    root: Path, monkeypatch: pytest.MonkeyPatch, character: str
) -> None:
    feed(monkeypatch, KEY + character)
    assert create(root) == 4
    assert not secret_path(root).exists()


def test_zapis_jako_root_ustawia_wlasciciela_root_i_prawa_0600(
    root: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    owners: list[str] = []
    monkeypatch.setattr(
        secrets_write, "ustaw_wlasciciela", lambda descriptor, account: owners.append(account)
    )
    feed(monkeypatch, KEY)
    assert create(root) == 0
    assert owners == ["root"]
    assert stat.S_IMODE(secret_path(root).stat().st_mode) == 0o600


def test_brak_prawa_do_restartu_daje_kod_3_bez_sudo_a_sekret_jest_zapisany(
    root: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    commands: list[Sequence[str]] = []

    def denied(command: Sequence[str]) -> subprocess.CompletedProcess[str]:
        commands.append(command)
        return subprocess.CompletedProcess(command, 1, "", "Failed: Access denied")

    monkeypatch.setattr(
        secrets,
        "restart_component",
        lambda component, environment: restart_component(component, environment, run=denied),
    )
    feed(monkeypatch, KEY)
    code = secrets.main(["--korzen", str(root), "zaloz", "billing", "stripe-secret-key"])
    assert code == 3
    assert "brak uprawnień do restartu" in capsys.readouterr().err
    assert commands[0][1:] == ["restart", "danaco-nexus-2-billing.target"]
    assert "sudo" not in " ".join(commands[0])
    assert secret_path(root).read_text() == KEY


def test_zadna_wartosc_nie_trafia_na_ekran_ani_do_dziennika(
    root: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    caplog: pytest.LogCaptureFixture,
) -> None:
    for name, value in (("stripe-secret-key", KEY), ("stripe-webhook-secret", WEBHOOK)):
        feed(monkeypatch, value)
        assert create(root, name) == 0
    feed(monkeypatch, "whsec_krotki")
    assert create(root, "stripe-webhook-secret-previous") == 2
    feed(monkeypatch, KEY + "$")
    assert create(root, "stripe-secret-key") == 2
    seen = capsys.readouterr()
    everything = seen.out + seen.err + caplog.text
    assert KEY not in everything
    assert WEBHOOK not in everything
