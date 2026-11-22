# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
"""Podpis manifestu wydania sprawdzany prawdziwym `cosign verify-blob` (krok „Polecenia uslugi przelacz i uslugi migruj, układ aplikacja/srodowiska/<srod>/”)."""

from __future__ import annotations

import os
import shutil
import subprocess
from pathlib import Path

import pytest

from services.environments import ServicePaths
from services.errors import SwitchError
from services.release_check import COSIGN_FALLBACK, find_cosign, verify_signature

COSIGN = shutil.which("cosign") or (str(COSIGN_FALLBACK) if COSIGN_FALLBACK.is_file() else None)

pytestmark = pytest.mark.skipif(COSIGN is None, reason="brak programu cosign")


@pytest.fixture
def signed(tmp_path: Path) -> tuple[ServicePaths, Path]:
    paths = ServicePaths(tmp_path / "environments", tmp_path / "releases", tmp_path / "locks")
    paths.signing_key().parent.mkdir(parents=True)
    keys = tmp_path / "keys"
    keys.mkdir()
    environment = {**os.environ, "COSIGN_PASSWORD": ""}
    subprocess.run(
        [COSIGN, "generate-key-pair"], cwd=keys, env=environment, check=True, capture_output=True
    )
    shutil.copy(keys / "cosign.pub", paths.signing_key())
    manifest = tmp_path / "manifest.json"
    manifest.write_text('{"commit": "abc"}', encoding="utf-8")
    subprocess.run(
        [
            COSIGN,
            "sign-blob",
            "--key",
            str(keys / "cosign.key"),
            "--bundle",
            f"{manifest}.bundle",
            "--use-signing-config=false",
            "--tlog-upload=false",
            "--yes",
            str(manifest),
        ],
        env=environment,
        check=True,
        capture_output=True,
    )
    return paths, manifest


def test_signature_of_untouched_manifest_passes(signed: tuple[ServicePaths, Path]) -> None:
    paths, manifest = signed
    assert find_cosign()
    verify_signature(paths, manifest)


def test_changed_manifest_fails_signature(signed: tuple[ServicePaths, Path]) -> None:
    paths, manifest = signed
    manifest.write_text('{"commit": "zmiana"}', encoding="utf-8")
    with pytest.raises(SwitchError, match="podpis"):
        verify_signature(paths, manifest)


def test_other_key_fails_signature(signed: tuple[ServicePaths, Path], tmp_path: Path) -> None:
    paths, manifest = signed
    other = tmp_path / "other"
    other.mkdir()
    subprocess.run(
        [COSIGN, "generate-key-pair"],
        cwd=other,
        env={**os.environ, "COSIGN_PASSWORD": ""},
        check=True,
        capture_output=True,
    )
    shutil.copy(other / "cosign.pub", paths.signing_key())
    with pytest.raises(SwitchError, match="podpis"):
        verify_signature(paths, manifest)


def test_missing_bundle_is_refused(signed: tuple[ServicePaths, Path]) -> None:
    paths, manifest = signed
    Path(f"{manifest}.bundle").unlink()
    with pytest.raises(SwitchError, match="brak"):
        verify_signature(paths, manifest)
