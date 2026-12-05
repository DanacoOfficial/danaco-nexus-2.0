# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           tests/integration/ai/builder/test_storage_footprint.py
# Responsibility:   Implements test_storage_footprint.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
import os
import uuid
from pathlib import Path

from nexus_builder_api.storage.connection import Connection
from nexus_builder_api.storage.drafts import DraftStore
from nexus_builder_api.storage.sites import create_site
from nexus_builder_api.storage.versions import VersionStore
from nexus_builder_domain.storage.blobs import BlobStore
from nexus_builder_domain.storage.limits import MEGABYTE, SiteLimits

VERSIONS = 50
LARGE_FILES = 4
LARGE_FILE_BYTES = 49 * MEGABYTE
MAX_FOOTPRINT_RATIO = 1.1


def disk_usage(root: Path) -> int:
    return sum(path.stat().st_size for path in root.rglob("*") if path.is_file())


def test_fifty_versions_of_200_mb_site_take_less_than_1_1_of_unique_files(
    connection: Connection, user_id: uuid.UUID, blob_store: Path
) -> None:
    drafts = DraftStore(connection, BlobStore(blob_store), SiteLimits())
    versions = VersionStore(connection)
    site = create_site(connection, user_id, "duza-strona", "Duża strona")
    unique_bytes = 0
    for number in range(LARGE_FILES):
        drafts.write_file(site, f"media/film-{number}.mp4", os.urandom(LARGE_FILE_BYTES))
        unique_bytes += LARGE_FILE_BYTES
    for number in range(VERSIONS):
        page = f"<h1>Wersja {number}</h1>".encode()
        drafts.write_file(site, "index.html", page)
        unique_bytes += len(page)
        versions.snapshot(site, f"wersja {number}")
    assert len(versions.list_versions(site)) == VERSIONS
    assert drafts.usage(site)[0] > 195 * MEGABYTE
    assert disk_usage(blob_store) < MAX_FOOTPRINT_RATIO * unique_bytes
    row = connection.execute("SELECT count(*) FROM builder.site_version_files").fetchone()
    assert row == (VERSIONS * (LARGE_FILES + 1),)

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
