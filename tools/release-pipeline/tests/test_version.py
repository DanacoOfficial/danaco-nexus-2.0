# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           tools/release-pipeline/tests/test_version.py
# Responsibility:   Implements test_version.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Manifest sum, jego weryfikacja i utwardzenie wersji."""

from __future__ import annotations

import hashlib
import os
import stat
from collections.abc import Callable, Iterator
from pathlib import Path

import pytest

from nexus_releases.errors import IntegrityError, ReleaseError
from nexus_releases.version import (
    MANIFEST_NAME,
    compute_checksums,
    harden,
    persist,
    read_release_manifest,
    verify_manifest,
    write_manifest,
)


@pytest.fixture
def version(tmp_path: Path) -> Iterator[Path]:
    """Katalog wersji z `pliki/`; po teście zwraca prawo zapisu, by pytest mógł go sprzątnąć."""
    root = tmp_path / "wersja.tmp"
    (root / "files" / "dist").mkdir(parents=True)
    (root / "files" / "app.py").write_text("print('x')\n")
    (root / "files" / "dist" / "index.html").write_text("<html></html>")
    (root / "files" / "uruchom.sh").write_text("#!/bin/sh\n")
    (root / "files" / "uruchom.sh").chmod(0o755)
    yield root
    for path in [root, *root.rglob("*"), tmp_path / "version"]:
        if path.exists() and not path.is_symlink():
            path.chmod(0o755)


def test_manifest_has_sha256sum_format_and_byte_order(version: Path) -> None:
    manifest = version / MANIFEST_NAME
    checksum = write_manifest(version / "files", manifest)
    content = manifest.read_text()
    checksums = {
        "app.py": hashlib.sha256(b"print('x')\n").hexdigest(),
        "dist/index.html": hashlib.sha256(b"<html></html>").hexdigest(),
        "uruchom.sh": hashlib.sha256(b"#!/bin/sh\n").hexdigest(),
    }
    assert content == "".join(f"{s}  ./{p}\n" for p, s in checksums.items())
    assert checksum == hashlib.sha256(content.encode()).hexdigest()
    assert read_release_manifest(manifest) == checksums
    assert not (version / f".{MANIFEST_NAME}.nowy").exists()


def test_links_to_files_are_not_in_manifest(version: Path) -> None:
    os.symlink("app.py", version / "files" / "alias.py")
    assert "alias.py" not in compute_checksums(version / "files")


def test_verification_passes_for_untouched_version(version: Path) -> None:
    manifest = version / MANIFEST_NAME
    checksum = write_manifest(version / "files", manifest)
    verify_manifest(version / "files", manifest, checksum)


@pytest.mark.parametrize(
    ("change", "expected_description"),
    [
        (lambda files: (files / "app.py").write_text("zmiana"), "zmienione ['app.py']"),
        (lambda files: (files / "dist" / "index.html").unlink(), "brakuje ['dist/index.html']"),
        (lambda files: (files / "nowy.txt").write_text("x"), "nadmiarowe ['nowy.txt']"),
    ],
    ids=["zmieniony", "brakujacy", "nadmiarowy"],
)
def test_verification_detects_changes(
    version: Path, change: Callable[[Path], object], expected_description: str
) -> None:
    manifest = version / MANIFEST_NAME
    write_manifest(version / "files", manifest)
    change(version / "files")
    with pytest.raises(IntegrityError, match=expected_description.replace("[", r"\[")):
        verify_manifest(version / "files", manifest)


def test_verification_detects_manifest_replacement(version: Path) -> None:
    manifest = version / MANIFEST_NAME
    checksum = write_manifest(version / "files", manifest)
    (version / "files" / "app.py").write_text("podmiana")
    write_manifest(version / "files", manifest)
    with pytest.raises(IntegrityError, match="Suma"):
        verify_manifest(version / "files", manifest, checksum)


def test_invalid_manifest_row(version: Path) -> None:
    manifest = version / MANIFEST_NAME
    manifest.write_text("to nie jest suma\n")
    with pytest.raises(IntegrityError, match="wiersz 1"):
        read_release_manifest(manifest)


def test_hardening_removes_write_keeping_execute_bit(version: Path) -> None:
    os.symlink("app.py", version / "files" / "alias.py")
    harden(version)
    for path in [version, *version.rglob("*")]:
        if not path.is_symlink():
            assert not stat.S_IMODE(path.stat().st_mode) & 0o222, path
    assert stat.S_IMODE((version / "files" / "uruchom.sh").stat().st_mode) == 0o555
    assert stat.S_IMODE((version / "files" / "app.py").stat().st_mode) == 0o444
    assert stat.S_IMODE((version / "files").stat().st_mode) == 0o555


def test_persist_renames_after_hardening_and_does_not_overwrite(version: Path, tmp_path: Path) -> None:
    target = tmp_path / "version"
    persist(version, target)
    assert target.is_dir() and not version.exists()
    assert not stat.S_IMODE((target / "files" / "app.py").stat().st_mode) & 0o222
    second = tmp_path / "wersja2.tmp"
    second.mkdir()
    with pytest.raises(ReleaseError, match="niezmienne"):
        persist(second, target)
    assert second.is_dir()


def test_virtual_environment_is_outside_checksums(tmp_path: Path) -> None:
    files = tmp_path / "files"
    (files / ".venv" / "bin").mkdir(parents=True)
    (files / ".venv" / "bin" / "python").write_text("x")
    (files / "app.py").write_text("print(1)\n")
    (files / "sub" / ".venv").mkdir(parents=True)
    (files / "sub" / ".venv" / "plik").write_text("y")
    assert set(compute_checksums(files)) == {"app.py", "sub/.venv/plik"}

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
