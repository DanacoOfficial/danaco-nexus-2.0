# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           tools/release-pipeline/tests/release/test_signing.py
# Responsibility:   Implements test_signing.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Podpis `cosign` manifestu."""

from __future__ import annotations

from pathlib import Path

import pytest

from nexus_releases import signing
from nexus_releases.errors import ReleaseError

from .helpers import PASSWORD


def test_signing_roundtrip_and_tamper(tmp_path: Path, key_pair: tuple[Path, Path, Path]) -> None:
    key, public, password = key_pair
    manifest = tmp_path / "manifest.json"
    manifest.write_text('{"a": 1}\n')
    signing.sign(manifest, key, password)
    signing.verify(manifest, public)
    manifest.write_text('{"a": 2}\n')
    with pytest.raises(ReleaseError, match="nie przechodzi weryfikacji"):
        signing.verify(manifest, public)
    wrong = tmp_path / "wrong"
    wrong.write_text("zle")
    with pytest.raises(ReleaseError, match="cosign sign-blob"):
        signing.sign(manifest, key, wrong)
    with pytest.raises(ReleaseError, match="Brak odczytu hasła"):
        signing.sign(manifest, key, tmp_path / "brak")
    assert PASSWORD not in (tmp_path / "manifest.json.bundle").read_text()

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
