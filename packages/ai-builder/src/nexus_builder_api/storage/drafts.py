# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/ai-builder/src/nexus_builder_api/storage/drafts.py
# Responsibility:   Implements drafts.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Szkic strony jako drzewo `builder.site_files`; treść plików leży w blobach na dysku."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from pathlib import PurePosixPath

from nexus_builder_domain.storage.blobs import BlobNotFoundError, BlobStore, digest_of
from nexus_builder_domain.storage.errors import SiteError
from nexus_builder_domain.storage.limits import MEGABYTE, SiteLimits
from nexus_builder_domain.storage.paths import check_file_path, is_text_path, media_type

from nexus_builder_api.storage.connection import Connection
from nexus_builder_api.storage.sites import SiteRef, lock_site, touch_site

REGISTER_BLOB = (
    "INSERT INTO builder.blobs (user_id, sha256, size, media_type) VALUES (%s, %s, %s, %s)"
    " ON CONFLICT (user_id, sha256) DO UPDATE SET orphaned_at = NULL"
)
UPSERT_FILE = (
    "INSERT INTO builder.site_files (site_id, user_id, path, blob_sha256, size)"
    " VALUES (%s, %s, %s, %s, %s)"
    " ON CONFLICT (site_id, path) DO UPDATE"
    " SET blob_sha256 = EXCLUDED.blob_sha256, size = EXCLUDED.size, updated_at = now()"
    " RETURNING updated_at"
)


@dataclass(frozen=True)
class FileEntry:
    path: str
    size: int
    sha256: bytes
    updated_at: datetime


class DraftStore:
    def __init__(
        self, connection: Connection, blobs: BlobStore, limits: SiteLimits | None = None
    ) -> None:
        self.connection = connection
        self.blobs = blobs
        self.limits = limits or SiteLimits()

    def usage(self, site: SiteRef) -> tuple[int, int]:
        """Funkcja zwraca łączny rozmiar w bajtach i liczbę plików szkicu."""
        (row,) = self.connection.execute(
            "SELECT coalesce(sum(size), 0)::bigint, count(*) FROM builder.site_files"
            " WHERE site_id = %s",
            (site.id,),
        ).fetchall()
        return int(row[0]), int(row[1])

    def list_files(self, site: SiteRef) -> list[FileEntry]:
        rows = self.connection.execute(
            "SELECT path, size, blob_sha256, updated_at FROM builder.site_files"
            ' WHERE site_id = %s ORDER BY path COLLATE "C"',
            (site.id,),
        ).fetchall()
        return [FileEntry(path, size, bytes(sha), updated) for path, size, sha, updated in rows]

    def read_file(self, site: SiteRef, path: str) -> bytes:
        normalized = check_file_path(path, self.limits)
        row = self.connection.execute(
            "SELECT blob_sha256 FROM builder.site_files WHERE site_id = %s AND path = %s",
            (site.id, normalized),
        ).fetchone()
        if row is None:
            raise SiteError(f"Plik {path!r} nie istnieje.")
        try:
            return self.blobs.read(site.user_id, bytes(row[0]))
        except BlobNotFoundError:
            raise SiteError(f"Treść pliku {path!r} jest niedostępna.") from None

    def read_text(self, site: SiteRef, path: str) -> str:
        normalized = check_file_path(path, self.limits)
        if not is_text_path(normalized):
            raise SiteError(f"{path!r} nie jest plikiem tekstowym.")
        return self.read_file(site, normalized).decode("utf-8", errors="replace")

    def write_text(self, site: SiteRef, path: str, content: str) -> FileEntry:
        normalized = check_file_path(path, self.limits)
        if not is_text_path(normalized):
            raise SiteError(f"{normalized}: treść tekstową zapisuj do plików tekstowych.")
        data = content.encode("utf-8")
        if len(data) > self.limits.max_text_bytes:
            limit = self.limits.max_text_bytes // MEGABYTE
            raise SiteError(f"Plik tekstowy jest zbyt duży (limit {limit} MB) – podziel go.")
        return self.write_file(site, normalized, data)

    def write_file(self, site: SiteRef, path: str, data: bytes) -> FileEntry:
        """Zapisuje plik szkicu; sprawdza ścieżkę, rozmiar pliku, rozmiar i liczbę plików strony."""
        normalized = check_file_path(path, self.limits)
        if len(data) > self.limits.max_file_bytes:
            raise SiteError(
                f"Plik jest zbyt duży (limit {self.limits.max_file_bytes // MEGABYTE} MB)."
            )
        lock_site(self.connection, site)
        self._check_tree_conflict(site, normalized)
        self._check_capacity(site, normalized, len(data))
        sha256 = digest_of(data)
        self.connection.execute(
            REGISTER_BLOB, (site.user_id, sha256, len(data), media_type(normalized))
        )
        self.blobs.put(site.user_id, data)
        (row,) = self.connection.execute(
            UPSERT_FILE, (site.id, site.user_id, normalized, sha256, len(data))
        ).fetchall()
        touch_site(self.connection, site)
        return FileEntry(normalized, len(data), sha256, row[0])

    def delete_file(self, site: SiteRef, path: str) -> None:
        normalized = check_file_path(path, self.limits)
        lock_site(self.connection, site)
        deleted = self.connection.execute(
            "DELETE FROM builder.site_files WHERE site_id = %s AND path = %s",
            (site.id, normalized),
        ).rowcount
        if deleted == 0:
            raise SiteError(f"Plik {path!r} nie istnieje.")
        touch_site(self.connection, site)

    def _check_tree_conflict(self, site: SiteRef, path: str) -> None:
        """Plik nie może leżeć tam, gdzie jest katalog, ani wewnątrz pliku."""
        parts = PurePosixPath(path).parts
        parents = ["/".join(parts[:end]) for end in range(1, len(parts))]
        row = self.connection.execute(
            "SELECT path FROM builder.site_files WHERE site_id = %s"
            " AND (path = ANY(%s) OR starts_with(path, %s)) LIMIT 1",
            (site.id, parents, f"{path}/"),
        ).fetchone()
        if row is not None:
            raise SiteError(
                f"Ścieżka {path!r} koliduje z istniejącym plikiem lub katalogiem {row[0]!r}."
            )

    def _check_capacity(self, site: SiteRef, path: str, new_size: int) -> None:
        size, count = self.usage(site)
        previous = self.connection.execute(
            "SELECT size FROM builder.site_files WHERE site_id = %s AND path = %s",
            (site.id, path),
        ).fetchone()
        if previous is None and count >= self.limits.max_files:
            raise SiteError(f"Strona ma już {self.limits.max_files} plików – usuń zbędne.")
        if size - (previous[0] if previous else 0) + new_size > self.limits.max_site_bytes:
            limit = self.limits.max_site_bytes // MEGABYTE
            raise SiteError(f"Przekroczony limit rozmiaru strony ({limit} MB).")

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
