# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/ai-builder/src/nexus_builder_api/storage/cleanup.py
# Responsibility:   Implements cleanup.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Sprzątanie magazynu blobów: oznaczanie osieroconych, kasowanie po karencji, pliki bez wiersza.

Blob jest osierocony, gdy nie odwołuje się do niego żaden plik szkicu (`site_files`) ani wersji
(`site_version_files`). Plik i wiersz znikają dopiero po karencji, więc świeży zapis i cofnięcie
zmiany nie tracą treści. Zadanie działa w roli `nexus_builder_maintenance` (bez RLS).
"""

from __future__ import annotations

import time
from dataclasses import dataclass
from datetime import timedelta

from nexus_builder_domain.storage.blobs import BlobStore

from nexus_builder_api.storage.connection import Connection

GRACE_PERIOD = timedelta(hours=24)
DELETE_BATCH_SIZE = 500
MARK_ORPHANS = (
    "UPDATE builder.blobs b SET orphaned_at = now() WHERE b.orphaned_at IS NULL"
    " AND NOT EXISTS (SELECT 1 FROM builder.site_files f"
    " WHERE f.user_id = b.user_id AND f.blob_sha256 = b.sha256)"
    " AND NOT EXISTS (SELECT 1 FROM builder.site_version_files v"
    " WHERE v.user_id = b.user_id AND v.blob_sha256 = b.sha256)"
)
UNMARK_REFERENCED = (
    "UPDATE builder.blobs b SET orphaned_at = NULL WHERE b.orphaned_at IS NOT NULL"
    " AND (EXISTS (SELECT 1 FROM builder.site_files f"
    " WHERE f.user_id = b.user_id AND f.blob_sha256 = b.sha256)"
    " OR EXISTS (SELECT 1 FROM builder.site_version_files v"
    " WHERE v.user_id = b.user_id AND v.blob_sha256 = b.sha256))"
)
LOCK_EXPIRED = (
    "SELECT b.user_id, b.sha256 FROM builder.blobs b WHERE b.orphaned_at < now() - %s"
    " AND NOT EXISTS (SELECT 1 FROM builder.site_files f"
    " WHERE f.user_id = b.user_id AND f.blob_sha256 = b.sha256)"
    " AND NOT EXISTS (SELECT 1 FROM builder.site_version_files v"
    " WHERE v.user_id = b.user_id AND v.blob_sha256 = b.sha256)"
    " LIMIT %s FOR UPDATE OF b SKIP LOCKED"
)


@dataclass(frozen=True)
class CleanupReport:
    marked: int
    unmarked: int
    deleted_blobs: int
    deleted_stray_files: int


class BlobCleaner:
    def __init__(
        self, connection: Connection, blobs: BlobStore, grace: timedelta = GRACE_PERIOD
    ) -> None:
        self.connection = connection
        self.blobs = blobs
        self.grace = grace

    def run(self) -> CleanupReport:
        """Pełny przebieg; wywołujący zatwierdza transakcję."""
        unmarked = self.unmark_referenced()
        marked = self.mark_orphans()
        deleted = 0
        while (batch := self.delete_expired(DELETE_BATCH_SIZE)) > 0:
            deleted += batch
        return CleanupReport(marked, unmarked, deleted, self.delete_stray_files())

    def mark_orphans(self) -> int:
        return self.connection.execute(MARK_ORPHANS).rowcount

    def unmark_referenced(self) -> int:
        return self.connection.execute(UNMARK_REFERENCED).rowcount

    def delete_expired(self, limit: int) -> int:
        """Usuwa do `limit` blobów osieroconych dłużej niż karencja: najpierw plik, potem wiersz.

        Wiersz jest zablokowany do końca transakcji, więc równoległy zapis tej samej treści czeka
        i rejestruje blob od nowa. Po awarii między usunięciem pliku a zatwierdzeniem wiersz
        zostaje osierocony bez pliku i następny przebieg go domyka.
        """
        rows = self.connection.execute(LOCK_EXPIRED, (self.grace, limit)).fetchall()
        for user_id, sha256 in rows:
            self.blobs.delete(user_id, bytes(sha256))
            self.connection.execute(
                "DELETE FROM builder.blobs WHERE user_id = %s AND sha256 = %s", (user_id, sha256)
            )
        return len(rows)

    def delete_stray_files(self) -> int:
        """Usuwa pliki starsze niż karencja, dla których nie ma wiersza w `blobs`."""
        threshold = time.time() - self.grace.total_seconds()
        deleted = 0
        for user_id in self.blobs.iter_users():
            registered = {
                bytes(row[0])
                for row in self.connection.execute(
                    "SELECT sha256 FROM builder.blobs WHERE user_id = %s", (user_id,)
                )
            }
            for sha256, path in self.blobs.iter_files(user_id):
                if sha256 not in registered and path.stat().st_mtime < threshold:
                    deleted += self.blobs.delete(user_id, sha256)
        return deleted

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
