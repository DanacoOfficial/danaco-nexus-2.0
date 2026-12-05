# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           tools/release-pipeline/tests/test_release_seal.py
# Responsibility:   Implements test_release_seal.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Nakładka utrwalająca wersje rejestru wydań: dowiązania twarde, prawa, rename, odmowy."""

from __future__ import annotations

import os
import stat
from collections.abc import Iterator
from pathlib import Path

import pytest

from nexus_releases.seal import seal

FIRST = "20261101-090000-11aa22bb"
SECOND = "20261102-090000-33cc44dd"


def _version(releases: Path, version: str, files: dict[str, str]) -> Path:
    temporary = releases / "apps" / "identity" / "versions" / f"{version}.tmp"
    for name, content in files.items():
        file = temporary / "files" / name
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text(content)
    (temporary / "manifest.json").write_text("{}")
    return temporary


def _seal(releases: Path, version: str) -> Path:
    return seal.seal(releases, "identity", version, owner=None)


def _all_entries(root: Path) -> list[Path]:
    return [root, *root.rglob("*")]


@pytest.fixture
def releases(tmp_path: Path) -> Iterator[Path]:
    yield tmp_path / "releases"
    for directory, _, _ in os.walk(tmp_path):
        Path(directory).chmod(0o755)


def test_first_version_is_sealed_and_renamed(releases: Path) -> None:
    _version(releases, FIRST, {"app.py": "print(1)\n", "sub/data.txt": "x"})
    final = _seal(releases, FIRST)
    assert final.name == FIRST and final.is_dir()
    assert not (final.parent / f"{FIRST}.tmp").exists()
    assert [entry for entry in _all_entries(final) if entry.stat().st_mode & 0o222] == []


def test_unchanged_files_are_hard_linked_to_previous_version(releases: Path) -> None:
    _version(releases, FIRST, {"same.txt": "same", "changed.txt": "old", "sub/deep.txt": "deep"})
    first = _seal(releases, FIRST)
    _version(releases, SECOND, {"same.txt": "same", "changed.txt": "new", "sub/deep.txt": "deep"})
    second = _seal(releases, SECOND)
    assert (second / "files/same.txt").stat().st_ino == (first / "files/same.txt").stat().st_ino
    assert (second / "files/same.txt").stat().st_nlink >= 2
    assert (second / "files/sub/deep.txt").stat().st_nlink >= 2
    assert (second / "files/changed.txt").stat().st_nlink == 1
    assert (second / "files/changed.txt").read_text() == "new"
    assert [entry for entry in _all_entries(second) if entry.stat().st_mode & 0o222] == []


def test_file_with_other_executable_bit_is_not_linked(releases: Path) -> None:
    _version(releases, FIRST, {"run.sh": "#!/bin/sh\n"})
    first = _seal(releases, FIRST)
    temporary = _version(releases, SECOND, {"run.sh": "#!/bin/sh\n"})
    (temporary / "files/run.sh").chmod(0o755)
    second = _seal(releases, SECOND)
    assert (second / "files/run.sh").stat().st_ino != (first / "files/run.sh").stat().st_ino


def test_symlink_inside_tree_is_kept_and_not_followed(releases: Path, tmp_path: Path) -> None:
    outside = tmp_path / "outside.txt"
    outside.write_text("poza")
    outside.chmod(0o666)
    temporary = _version(releases, FIRST, {"app.py": "x"})
    (temporary / "files" / "link").symlink_to(outside)
    final = _seal(releases, FIRST)
    assert (final / "files" / "link").is_symlink()
    assert stat.S_IMODE(outside.stat().st_mode) == 0o666


def test_ecosystem_version_is_sealed_without_linking(releases: Path) -> None:
    temporary = releases / "ecosystem" / f"{FIRST}.tmp"
    temporary.mkdir(parents=True)
    (temporary / "components.lock.json").write_text("{}")
    final = seal.seal(releases, None, FIRST, owner=None)
    assert (final / "components.lock.json").is_file()
    assert final.stat().st_mode & 0o222 == 0


@pytest.mark.parametrize(
    ("component", "version"),
    [("../x", FIRST), ("Identity", FIRST), ("identity", "1.0"), ("identity", FIRST + "/..")],
)
def test_invalid_arguments_are_refused(releases: Path, component: str, version: str) -> None:
    with pytest.raises(seal.SealError, match="Niepoprawny"):
        seal.seal(releases, component, version, owner=None)


def test_missing_temporary_directory_is_refused(releases: Path) -> None:
    with pytest.raises(seal.SealError, match="Brak katalogu"):
        _seal(releases, FIRST)


def test_symlinked_temporary_directory_is_refused(releases: Path, tmp_path: Path) -> None:
    target = tmp_path / "elsewhere"
    target.mkdir()
    versions = releases / "apps" / "identity" / "versions"
    versions.mkdir(parents=True)
    (versions / f"{FIRST}.tmp").symlink_to(target)
    with pytest.raises(seal.SealError, match="Brak katalogu"):
        _seal(releases, FIRST)


def test_existing_version_is_not_overwritten(releases: Path) -> None:
    _version(releases, FIRST, {"a": "1"})
    _seal(releases, FIRST)
    _version(releases, FIRST, {"a": "2"})
    with pytest.raises(seal.SealError, match="już istnieje"):
        _seal(releases, FIRST)


def test_foreign_owner_is_refused(releases: Path) -> None:
    _version(releases, FIRST, {"a": "1"})
    with pytest.raises(seal.SealError, match="nie należy do konta potoku"):
        seal.seal(releases, "identity", FIRST, owner=None, expected_uid=os.getuid() + 1)


def test_main_refuses_non_root(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(os, "geteuid", lambda: 1000)
    assert seal.main(["identity", FIRST]) == 1


def test_main_refuses_wrong_arguments(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(os, "geteuid", lambda: 0)
    assert seal.main(["identity"]) == 1


def test_prepare_creates_component_directories(releases: Path) -> None:
    base = seal.prepare(releases, "identity", owner=None)
    assert stat.S_IMODE((base / "versions").stat().st_mode) == 0o1755
    assert stat.S_IMODE((base / "channels").stat().st_mode) == 0o755
    seal.prepare(releases, "identity", owner=None)


def test_prepare_refuses_invalid_component(releases: Path) -> None:
    with pytest.raises(seal.SealError, match="Niepoprawny"):
        seal.prepare(releases, "../x", owner=None)

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
