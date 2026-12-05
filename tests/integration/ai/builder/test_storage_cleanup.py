# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           tests/integration/ai/builder/test_storage_cleanup.py
# Responsibility:   Implements test_storage_cleanup.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
import os
import time
import uuid
from collections.abc import Iterator
from pathlib import Path

import pytest
from builder_schema import acting_as
from builder_services import Cluster
from nexus_builder_api.storage.cleanup import BlobCleaner, CleanupReport
from nexus_builder_api.storage.connection import Connection
from nexus_builder_api.storage.drafts import DraftStore
from nexus_builder_api.storage.sites import SiteRef, create_site
from nexus_builder_api.storage.versions import VersionStore
from nexus_builder_domain.storage.blobs import BlobStore

DAY_SECONDS = 24 * 3600


@pytest.fixture
def blobs(blob_store: Path) -> BlobStore:
    return BlobStore(blob_store)


@pytest.fixture
def site(connection: Connection, user_id: uuid.UUID) -> SiteRef:
    return create_site(connection, user_id, "kawiarnia", "Kawiarnia")


@pytest.fixture
def drafts(connection: Connection, blobs: BlobStore) -> DraftStore:
    return DraftStore(connection, blobs)


@pytest.fixture
def maintenance(schema_database: Cluster, blobs: BlobStore) -> Iterator[BlobCleaner]:
    with acting_as(schema_database, "nexus_builder_maintenance") as connection:
        yield BlobCleaner(connection, blobs)


def age_orphans(connection: Connection, hours: int) -> None:
    connection.execute(
        "UPDATE builder.blobs SET orphaned_at = now() - make_interval(hours => %s)"
        " WHERE orphaned_at IS NOT NULL",
        (hours,),
    )


def blob_rows(connection: Connection) -> int:
    row = connection.execute("SELECT count(*) FROM builder.blobs").fetchone()
    assert row is not None
    return int(row[0])


def make_old(path: Path) -> None:
    old = time.time() - 2 * DAY_SECONDS
    os.utime(path, (old, old))


def test_cleaner_runs_with_account_connection_in_one_transaction(
    connection: Connection, blobs: BlobStore, drafts: DraftStore, site: SiteRef
) -> None:
    entry = drafts.write_text(site, "a.txt", "tresc")
    drafts.delete_file(site, "a.txt")
    cleaner = BlobCleaner(connection, blobs)
    assert cleaner.run() == CleanupReport(1, 0, 0, 0)
    assert blobs.exists(site.user_id, entry.sha256)
    age_orphans(connection, 25)
    assert cleaner.run() == CleanupReport(0, 0, 1, 0)
    assert not blobs.exists(site.user_id, entry.sha256)
    assert blob_rows(connection) == 0


def test_referenced_blobs_are_never_marked(
    connection: Connection, blobs: BlobStore, drafts: DraftStore, site: SiteRef
) -> None:
    kept = drafts.write_text(site, "a.txt", "w szkicu")
    versioned = drafts.write_text(site, "b.txt", "w wersji")
    VersionStore(connection).snapshot(site)
    drafts.delete_file(site, "b.txt")
    report = BlobCleaner(connection, blobs).run()
    assert report == CleanupReport(0, 0, 0, 0)
    assert blobs.exists(site.user_id, kept.sha256)
    assert blobs.exists(site.user_id, versioned.sha256)


def test_blob_used_again_after_marking_is_unmarked(
    connection: Connection, blobs: BlobStore, drafts: DraftStore, site: SiteRef
) -> None:
    drafts.write_text(site, "a.txt", "tresc")
    VersionStore(connection).snapshot(site)
    drafts.delete_file(site, "a.txt")
    connection.execute("UPDATE builder.blobs SET orphaned_at = now() - interval '25 hours'")
    cleaner = BlobCleaner(connection, blobs)
    assert cleaner.delete_expired(10) == 0
    assert cleaner.run() == CleanupReport(0, 1, 0, 0)
    assert blob_rows(connection) == 1


def test_expired_blobs_are_deleted_in_batches(
    connection: Connection, blobs: BlobStore, drafts: DraftStore, site: SiteRef
) -> None:
    for number in range(5):
        drafts.write_text(site, f"p{number}.txt", f"tresc {number}")
        drafts.delete_file(site, f"p{number}.txt")
    cleaner = BlobCleaner(connection, blobs)
    cleaner.mark_orphans()
    age_orphans(connection, 30)
    assert cleaner.delete_expired(2) == 2
    assert cleaner.delete_expired(10) == 3
    assert cleaner.delete_expired(10) == 0
    assert blob_rows(connection) == 0


def test_row_without_file_is_removed_after_interrupted_run(
    connection: Connection, blobs: BlobStore, drafts: DraftStore, site: SiteRef
) -> None:
    entry = drafts.write_text(site, "a.txt", "tresc")
    drafts.delete_file(site, "a.txt")
    blobs.delete(site.user_id, entry.sha256)
    BlobCleaner(connection, blobs).mark_orphans()
    age_orphans(connection, 30)
    assert BlobCleaner(connection, blobs).run() == CleanupReport(0, 0, 1, 0)
    assert blob_rows(connection) == 0


def test_stray_files_are_removed_only_after_grace(
    connection: Connection, blobs: BlobStore, drafts: DraftStore, site: SiteRef
) -> None:
    registered = drafts.write_text(site, "a.txt", "w bazie")
    old_stray = blobs.put(site.user_id, b"stary bez wiersza")
    fresh_stray = blobs.put(site.user_id, b"swiezy bez wiersza")
    make_old(blobs.path_for(site.user_id, old_stray.sha256))
    make_old(blobs.path_for(site.user_id, registered.sha256))
    (blobs.root / "nie-konto").mkdir()
    assert BlobCleaner(connection, blobs).delete_stray_files() == 1
    assert not blobs.exists(site.user_id, old_stray.sha256)
    assert blobs.exists(site.user_id, fresh_stray.sha256)
    assert blobs.exists(site.user_id, registered.sha256)


def test_maintenance_role_cleans_blobs_of_all_accounts(
    schema_database: Cluster, blobs: BlobStore, maintenance: BlobCleaner
) -> None:
    owners = [uuid.uuid4(), uuid.uuid4()]
    for owner in owners:
        stored = blobs.put(owner, owner.bytes)
        maintenance.connection.execute(
            "INSERT INTO builder.blobs (user_id, sha256, size, media_type, orphaned_at)"
            " VALUES (%s, %s, %s, 'text/plain', now() - interval '25 hours')",
            (owner, stored.sha256, stored.size),
        )
    assert maintenance.run() == CleanupReport(0, 0, 2, 0)
    assert all(not path.exists() for path in blobs.root.glob("*/*"))

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
