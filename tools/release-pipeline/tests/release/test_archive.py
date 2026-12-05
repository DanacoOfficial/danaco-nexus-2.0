# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           tools/release-pipeline/tests/release/test_archive.py
# Responsibility:   Implements test_archive.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Archiwum `tar` + `zstd`: powtarzalność i odmowa ścieżek spoza katalogu."""

from __future__ import annotations

import io
import subprocess
import tarfile
from pathlib import Path

import pytest

from nexus_releases.archive import pack, unpack
from nexus_releases.errors import ReleaseError


def test_pack_unpack_roundtrip_and_traversal_is_refused(tmp_path: Path) -> None:
    source = tmp_path / "src"
    (source / "sub").mkdir(parents=True)
    (source / "sub" / "a.txt").write_text("a")
    archive = tmp_path / "a.tar.zst"
    pack(source, archive, 1_700_000_000)
    target = tmp_path / "out"
    unpack(archive, target)
    assert (target / "sub" / "a.txt").read_text() == "a"
    evil = tmp_path / "evil.tar"
    with tarfile.open(evil, "w") as tar:
        info = tarfile.TarInfo("../poza.txt")
        info.size = 1
        tar.addfile(info, io.BytesIO(b"x"))
    subprocess.run(["zstd", "-q", str(evil), "-o", str(tmp_path / "evil.tar.zst")], check=True)
    with pytest.raises(ReleaseError, match="nie daje się rozpakować"):
        unpack(tmp_path / "evil.tar.zst", tmp_path / "evil-out")
    assert not (tmp_path / "poza.txt").exists()


def test_unpack_reports_zstd_failure(tmp_path: Path) -> None:
    broken = tmp_path / "b.tar.zst"
    broken.write_bytes(b"nie zstd")
    with pytest.raises(ReleaseError):
        unpack(broken, tmp_path / "out")

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
