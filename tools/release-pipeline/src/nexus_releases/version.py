# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           tools/release-pipeline/src/nexus_releases/version.py
# Responsibility:   Implements version.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Niezmienna wersja składnika: manifest sum SHA-256, weryfikacja i utwardzenie."""

from __future__ import annotations

import hashlib
import os
import stat
from pathlib import Path

from .errors import IntegrityError, ReleaseError

MANIFEST_NAME = "MANIFEST.sha256"
PYTHON_ENVIRONMENT_DIRECTORY = ".venv"
_BLOCK = 1024 * 1024
_WRITE = stat.S_IWUSR | stat.S_IWGRP | stat.S_IWOTH


def file_checksum(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as file:
        while block := file.read(_BLOCK):
            digest.update(block)
    return digest.hexdigest()


def compute_checksums(files: Path) -> dict[str, str]:
    """Funkcja zwraca sumy zwykłych plików drzewa (bez dowiązań i bez `.venv` w korzeniu) w
    kolejności bajtowej.

    `.venv` powstaje przy przyjęciu z blokady i ma bezwzględne ścieżki interpretera, więc nie
    należy do sum artefaktu; jego zgodność z blokadą sprawdza `venv.check_conformance`.
    """
    checksums: dict[str, str] = {}
    for directory, subdirectories, names in os.walk(files):
        if Path(directory) == files:
            subdirectories[:] = [name for name in subdirectories if name != PYTHON_ENVIRONMENT_DIRECTORY]
        for name in names:
            path = Path(directory, name)
            if not path.is_symlink():
                checksums[path.relative_to(files).as_posix()] = file_checksum(path)
    return dict(sorted(checksums.items(), key=lambda entry: entry[0].encode()))


def write_manifest(files: Path, manifest: Path) -> str:
    """Zapisuje manifest w formacie `sha256sum` i zwraca sumę samego manifestu.

    Zapis przez plik tymczasowy: czytelnik nie zobaczy niepełnego manifestu.
    """
    rows = (f"{checksum}  ./{path}\n" for path, checksum in compute_checksums(files).items())
    temporary = manifest.with_name(f".{manifest.name}.nowy")
    temporary.write_text("".join(rows), encoding="utf-8")
    os.replace(temporary, manifest)
    return file_checksum(manifest)


def read_release_manifest(manifest: Path) -> dict[str, str]:
    entries: dict[str, str] = {}
    for numer, row in enumerate(manifest.read_text(encoding="utf-8").splitlines(), start=1):
        checksum, separator, path = row.partition("  ")
        if len(checksum) != 64 or not separator or not path:
            raise IntegrityError(f"{manifest}: niepoprawny wiersz {numer}.")
        entries[path.removeprefix("./")] = checksum
    return entries


def verify_manifest(files: Path, manifest: Path, manifest_checksum: str | None = None) -> None:
    """Sprawdza, że drzewo `pliki` odpowiada manifestowi (i sumie manifestu, gdy podana)."""
    if manifest_checksum is not None and file_checksum(manifest) != manifest_checksum:
        raise IntegrityError(f"Suma {manifest} różni się od zapisanej w manifeście wydania.")
    expected = read_release_manifest(manifest)
    actual = compute_checksums(files)
    missing = sorted(expected.keys() - actual.keys())
    excess = sorted(actual.keys() - expected.keys())
    shared = expected.keys() & actual.keys()
    changed = sorted(
        path for path in shared if expected[path] != actual[path]
    )
    if missing or excess or changed:
        raise IntegrityError(
            f"Wersja różni się od manifestu: brakuje {missing}, zmienione {changed}, "
            f"nadmiarowe {excess}."
        )


def harden(directory: Path) -> None:
    """Odbiera prawo zapisu w całym drzewie; zmianę właściciela na root robi nakładka serwera."""
    for root, directories, names in os.walk(directory, topdown=False):
        for name in [*names, *directories]:
            path = Path(root, name)
            if not path.is_symlink():
                _revoke_write(path)
    _revoke_write(directory)


def _revoke_write(path: Path) -> None:
    path.chmod(stat.S_IMODE(path.stat().st_mode) & ~_WRITE)


def persist(temporary: Path, target: Path) -> None:
    """Utwardza wersję w katalogu `<wersja>.tmp` i przemianowuje ją na `<wersja>` (rename(2))."""
    if target.exists():
        raise ReleaseError(f"Wersja {target.name} już istnieje; wersje są niezmienne.")
    harden(temporary)
    os.rename(temporary, target)

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
