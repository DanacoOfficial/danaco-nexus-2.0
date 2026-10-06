"""Podpis `cosign` manifestu."""

from __future__ import annotations

from pathlib import Path

import pytest

from nexus_releases import signing
from nexus_releases.errors import BladWydania

from .helpers import PASSWORD


def test_signing_roundtrip_and_tamper(tmp_path: Path, key_pair: tuple[Path, Path, Path]) -> None:
    key, public, password = key_pair
    manifest = tmp_path / "manifest.json"
    manifest.write_text('{"a": 1}\n')
    signing.sign(manifest, key, password)
    signing.verify(manifest, public)
    manifest.write_text('{"a": 2}\n')
    with pytest.raises(BladWydania, match="nie przechodzi weryfikacji"):
        signing.verify(manifest, public)
    wrong = tmp_path / "wrong"
    wrong.write_text("zle")
    with pytest.raises(BladWydania, match="cosign sign-blob"):
        signing.sign(manifest, key, wrong)
    with pytest.raises(BladWydania, match="Brak odczytu hasła"):
        signing.sign(manifest, key, tmp_path / "brak")
    assert PASSWORD not in (tmp_path / "manifest.json.bundle").read_text()
