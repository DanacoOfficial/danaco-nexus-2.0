# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/ai-builder/src/nexus_builder_api/storage/versions.py
# Responsibility:   Implements versions.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Wersje strony jako manifesty (`site_versions`, `site_version_files`) bez kopiowania plików.

Migawka zapisuje tylko listę ścieżek i sum treści; same pliki zostają w blobach. Wersji jest
najwyżej `max_versions` na stronę, ale wersje z wdrożeniem nigdy nie są usuwane.
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass
from datetime import datetime
from typing import Literal

from nexus_builder_domain.storage.errors import SiteError
from nexus_builder_domain.storage.limits import SiteLimits

from nexus_builder_api.storage.connection import Connection
from nexus_builder_api.storage.sites import SiteRef, lock_site, touch_site

Author = Literal["user", "agent", "system"]
MAX_NOTE_LENGTH = 300
INSERT_VERSION = (
    "INSERT INTO builder.site_versions"
    " (site_id, number, note, created_by, run_id, file_count, total_size)"
    " SELECT %s,"
    " coalesce((SELECT max(number) FROM builder.site_versions WHERE site_id = %s), 0) + 1,"
    " %s, %s, %s, count(*), coalesce(sum(size), 0) FROM builder.site_files WHERE site_id = %s"
    " RETURNING id, number, note, created_by, run_id, file_count, total_size, created_at"
)
SELECT_VERSIONS = (
    "SELECT id, number, note, created_by, run_id, file_count, total_size, created_at"
    " FROM builder.site_versions WHERE site_id = %s ORDER BY number DESC"
)
SELECT_VERSION = (
    "SELECT id, number, note, created_by, run_id, file_count, total_size, created_at"
    " FROM builder.site_versions WHERE site_id = %s AND id = %s"
)
COPY_MANIFEST = (
    "INSERT INTO builder.site_version_files (version_id, user_id, path, blob_sha256, size)"
    " SELECT %s, user_id, path, blob_sha256, size FROM builder.site_files WHERE site_id = %s"
)
PRUNE = (
    "DELETE FROM builder.site_versions WHERE id IN ("
    " SELECT v.id FROM builder.site_versions v WHERE v.site_id = %(site)s"
    " AND v.id <> ALL(%(keep)s)"
    " AND NOT EXISTS (SELECT 1 FROM builder.deployments d WHERE d.version_id = v.id)"
    " ORDER BY v.number LIMIT greatest(0,"
    " (SELECT count(*) FROM builder.site_versions WHERE site_id = %(site)s) - %(max)s))"
)


@dataclass(frozen=True)
class VersionEntry:
    id: uuid.UUID
    number: int
    note: str
    created_by: str
    run_id: uuid.UUID | None
    file_count: int
    total_size: int
    created_at: datetime


@dataclass(frozen=True)
class ManifestEntry:
    path: str
    size: int
    sha256: bytes


class VersionStore:
    def __init__(self, connection: Connection, limits: SiteLimits | None = None) -> None:
        self.connection = connection
        self.limits = limits or SiteLimits()

    def snapshot(
        self,
        site: SiteRef,
        note: str = "",
        created_by: Author = "user",
        run_id: uuid.UUID | None = None,
        keep: tuple[uuid.UUID, ...] = (),
    ) -> VersionEntry:
        """Zapisuje migawkę szkicu jako nową wersję i usuwa najstarsze ponad limit.

        Wersje z wdrożeniem oraz wersje z `keep` nie są usuwane, więc przy samych wersjach
        wdrożonych liczba wersji może przekroczyć limit.
        """
        lock_site(self.connection, site)
        (row,) = self.connection.execute(
            INSERT_VERSION,
            (site.id, site.id, note.strip()[:MAX_NOTE_LENGTH], created_by, run_id, site.id),
        ).fetchall()
        version = VersionEntry(*row)
        self.connection.execute(COPY_MANIFEST, (version.id, site.id))
        self.connection.execute(
            PRUNE,
            {"site": site.id, "keep": [version.id, *keep], "max": self.limits.max_versions},
        )
        return version

    def list_versions(self, site: SiteRef) -> list[VersionEntry]:
        rows = self.connection.execute(SELECT_VERSIONS, (site.id,)).fetchall()
        return [VersionEntry(*row) for row in rows]

    def get_version(self, site: SiteRef, version_id: uuid.UUID) -> VersionEntry:
        row = self.connection.execute(SELECT_VERSION, (site.id, version_id)).fetchone()
        if row is None:
            raise SiteError("Nie ma takiej wersji strony.")
        return VersionEntry(*row)

    def manifest(self, site: SiteRef, version_id: uuid.UUID) -> list[ManifestEntry]:
        self.get_version(site, version_id)
        rows = self.connection.execute(
            "SELECT path, size, blob_sha256 FROM builder.site_version_files"
            ' WHERE version_id = %s ORDER BY path COLLATE "C"',
            (version_id,),
        ).fetchall()
        return [ManifestEntry(path, size, bytes(sha)) for path, size, sha in rows]

    def is_protected(self, version_id: uuid.UUID) -> bool:
        """Czy wersja ma wdrożenie (a więc nie może zostać usunięta)."""
        row = self.connection.execute(
            "SELECT EXISTS (SELECT 1 FROM builder.deployments WHERE version_id = %s)",
            (version_id,),
        ).fetchone()
        return bool(row and row[0])

    def restore(
        self, site: SiteRef, version_id: uuid.UUID, created_by: Author = "user"
    ) -> VersionEntry:
        """Przywraca szkic z wersji; bieżący szkic zapisuje wcześniej jako nową wersję."""
        target = self.get_version(site, version_id)
        safety = self.snapshot(
            site, f"Przed przywróceniem wersji {target.number}", created_by, keep=(target.id,)
        )
        self.connection.execute("DELETE FROM builder.site_files WHERE site_id = %s", (site.id,))
        self.connection.execute(
            "INSERT INTO builder.site_files (site_id, user_id, path, blob_sha256, size)"
            " SELECT %s, user_id, path, blob_sha256, size FROM builder.site_version_files"
            " WHERE version_id = %s",
            (site.id, target.id),
        )
        touch_site(self.connection, site)
        return safety

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
