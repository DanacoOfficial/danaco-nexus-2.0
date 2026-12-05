# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/ai-builder/src/nexus_builder_domain/storage/blobs.py
# Responsibility:   Implements blobs.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Magazyn plików na dysku, adresowany treścią (SHA-256) w obrębie jednego konta.

Układ: `<korzeń>/<user_id>/<sha[0:2]>/<sha[2:4]>/<sha256>`. Deduplikacja działa tylko w ramach
konta, więc nie ma kanału bocznego „czy taki plik istnieje u kogoś”, a usunięcie danych konta
to usunięcie jego katalogu.
"""

from __future__ import annotations

import hashlib
import os
import shutil
import tempfile
import uuid
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path

DIGEST_LENGTH = 32


class BlobNotFoundError(FileNotFoundError):
    """Wyjątek oznacza brak pliku o podanej sumie w magazynie konta."""


@dataclass(frozen=True)
class StoredBlob:
    sha256: bytes
    size: int


def digest_of(data: bytes) -> bytes:
    return hashlib.sha256(data).digest()


def _check_digest(sha256: bytes) -> str:
    if len(sha256) != DIGEST_LENGTH:
        raise ValueError("Suma SHA-256 musi mieć 32 bajty.")
    return sha256.hex()


class BlobStore:
    def __init__(self, root: Path) -> None:
        self.root = root

    def user_directory(self, user_id: uuid.UUID) -> Path:
        return self.root / str(user_id)

    def path_for(self, user_id: uuid.UUID, sha256: bytes) -> Path:
        name = _check_digest(sha256)
        return self.user_directory(user_id) / name[:2] / name[2:4] / name

    def exists(self, user_id: uuid.UUID, sha256: bytes) -> bool:
        return self.path_for(user_id, sha256).is_file()

    def put(self, user_id: uuid.UUID, data: bytes) -> StoredBlob:
        """Zapisuje treść atomowo; plik o tej samej sumie i rozmiarze zostaje bez zmian."""
        sha256 = digest_of(data)
        target = self.path_for(user_id, sha256)
        if not (target.is_file() and target.stat().st_size == len(data)):
            self._write_atomic(target, data)
        return StoredBlob(sha256=sha256, size=len(data))

    def read(self, user_id: uuid.UUID, sha256: bytes) -> bytes:
        try:
            return self.path_for(user_id, sha256).read_bytes()
        except FileNotFoundError:
            raise BlobNotFoundError(sha256.hex()) from None

    def delete(self, user_id: uuid.UUID, sha256: bytes) -> bool:
        """Usuwa plik; zwraca, czy istniał. Puste katalogi pośrednie zostają usunięte."""
        target = self.path_for(user_id, sha256)
        try:
            target.unlink()
        except FileNotFoundError:
            return False
        for parent in (target.parent, target.parent.parent):
            try:
                parent.rmdir()
            except OSError:
                break
        return True

    def delete_user(self, user_id: uuid.UUID) -> None:
        shutil.rmtree(self.user_directory(user_id), ignore_errors=True)

    def iter_users(self) -> Iterator[uuid.UUID]:
        """Konta mające katalog w magazynie; pomija katalogi o nazwie innej niż identyfikator."""
        if not self.root.is_dir():
            return
        for path in self.root.iterdir():
            try:
                yield uuid.UUID(path.name)
            except ValueError:
                continue

    def iter_files(self, user_id: uuid.UUID) -> Iterator[tuple[bytes, Path]]:
        """Pliki konta: suma i ścieżka; pomija pliki tymczasowe zapisów w toku."""
        base = self.user_directory(user_id)
        if not base.is_dir():
            return
        for path in base.glob("??/??/*"):
            if len(path.name) == DIGEST_LENGTH * 2 and path.is_file():
                yield bytes.fromhex(path.name), path

    def _write_atomic(self, target: Path, data: bytes) -> None:
        target.parent.mkdir(parents=True, exist_ok=True)
        handle, temporary = tempfile.mkstemp(dir=target.parent, prefix=".write-")
        try:
            with os.fdopen(handle, "wb") as output:
                output.write(data)
                output.flush()
                os.fsync(output.fileno())
            os.replace(temporary, target)
        except BaseException:
            Path(temporary).unlink(missing_ok=True)
            raise

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
