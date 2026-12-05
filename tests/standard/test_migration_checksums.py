# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           tests/standard/test_migration_checksums.py
# Responsibility:   Implements test_migration_checksums.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Test sum kontrolnych migracji baz danych: treść zastosowanej migracji nie zmienia się (wykaz
`databases/migration-checksums.tsv`).

Wykaz zawiera ścieżkę i sumę SHA-256 każdego pliku migracji (`versions/*.py`, migracje SQL i
dziennik Drizzle). Zmiana treści migracji,
która mogła zostać zastosowana w bazie, zmienia sumę i test zgłasza różnicę; nowa migracja wymaga
dopisania wiersza do wykazu.
Wykaz odtwarza polecenie `python3 tests/standard/test_migration_checksums.py --write`.
"""

import hashlib
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
MIGRATIONS = ROOT / "databases" / "migrations"
MANIFEST = ROOT / "databases" / "migration-checksums.tsv"
MIGRATION_SUFFIXES = (".py", ".sql")


def migration_files() -> list[Path]:
    """Funkcja zwraca pliki migracji: rewizje Alembic (`versions/`), migracje SQL i dziennik z
    migawką Drizzle (`meta/`)."""
    found = []
    for path in sorted(MIGRATIONS.rglob("*")):
        relative = path.relative_to(MIGRATIONS).as_posix()
        if not path.is_file():
            continue
        if "/versions/" in f"/{relative}" and path.suffix in MIGRATION_SUFFIXES or path.suffix == ".sql" or "/meta/" in f"/{relative}":
            found.append(path)
    return found


def checksums() -> dict[str, str]:
    return {path.relative_to(ROOT).as_posix(): hashlib.sha256(path.read_bytes()).hexdigest() for path in migration_files()}


def read_manifest() -> dict[str, str]:
    rows = {}
    for line in MANIFEST.read_text(encoding="utf-8").splitlines():
        if line and not line.startswith("#"):
            path, digest = line.split("\t")
            rows[path] = digest
    return rows


class MigrationChecksumTests(unittest.TestCase):
    def test_every_migration_is_in_the_manifest(self) -> None:
        missing = sorted(set(checksums()) - set(read_manifest()))
        self.assertEqual(missing, [], "migracje spoza wykazu: dopisz je poleceniem --write po sprawdzeniu, że nie były zmieniane")

    def test_manifest_has_no_removed_migration(self) -> None:
        removed = sorted(set(read_manifest()) - set(checksums()))
        self.assertEqual(removed, [], "migracje z wykazu, których nie ma w drzewie: zastosowana migracja nie może zniknąć")

    def test_migration_content_is_unchanged(self) -> None:
        manifest = read_manifest()
        changed = sorted(path for path, digest in checksums().items() if path in manifest and manifest[path] != digest)
        self.assertEqual(changed, [], "treść migracji różni się od sumy z wykazu: zastosowanej migracji nie wolno zmieniać")


def write_manifest() -> None:
    lines = ["# path\tsha256 (treść migracji bajt w bajt; zastosowanej migracji nie zmienia się)"]
    lines += [f"{path}\t{digest}" for path, digest in checksums().items()]
    MANIFEST.write_text("\n".join(lines) + "\n", encoding="utf-8")


if __name__ == "__main__":
    if sys.argv[1:] == ["--write"]:
        write_manifest()
    else:
        unittest.main()

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
