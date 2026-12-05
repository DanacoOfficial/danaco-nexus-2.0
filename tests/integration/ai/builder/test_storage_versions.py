# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           tests/integration/ai/builder/test_storage_versions.py
# Responsibility:   Implements test_storage_versions.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
import uuid
from pathlib import Path

import pytest
from nexus_builder_api.storage.connection import Connection
from nexus_builder_api.storage.drafts import DraftStore
from nexus_builder_api.storage.sites import SiteRef, create_site
from nexus_builder_api.storage.versions import VersionEntry, VersionStore
from nexus_builder_domain.storage.blobs import BlobStore
from nexus_builder_domain.storage.errors import SiteError
from nexus_builder_domain.storage.limits import SiteLimits


@pytest.fixture
def site(connection: Connection, user_id: uuid.UUID) -> SiteRef:
    return create_site(connection, user_id, "kawiarnia", "Kawiarnia")


@pytest.fixture
def drafts(connection: Connection, blob_store: Path) -> DraftStore:
    return DraftStore(connection, BlobStore(blob_store))


def versions_with_limit(connection: Connection, limit: int) -> VersionStore:
    return VersionStore(connection, SiteLimits(max_versions=limit))


def deploy(connection: Connection, site: SiteRef, version: VersionEntry) -> None:
    connection.execute(
        "INSERT INTO builder.deployments (site_id, version_id, status, created_by, user_id)"
        " VALUES (%s, %s, 'superseded', 'user', %s)",
        (site.id, version.id, site.user_id),
    )


def numbers(store: VersionStore, site: SiteRef) -> list[int]:
    return [entry.number for entry in store.list_versions(site)]


def test_snapshot_records_manifest_without_copying_files(
    connection: Connection, drafts: DraftStore, site: SiteRef
) -> None:
    drafts.write_text(site, "index.html", "<h1>1</h1>")
    drafts.write_file(site, "img/a.png", b"\x89PNG")
    store = VersionStore(connection)
    version = store.snapshot(site, "  pierwsza  ", "agent")
    assert (version.number, version.note, version.created_by) == (1, "pierwsza", "agent")
    assert (version.file_count, version.total_size) == (2, len("<h1>1</h1>") + 4)
    assert [(entry.path, entry.size) for entry in store.manifest(site, version.id)] == [
        ("img/a.png", 4),
        ("index.html", len("<h1>1</h1>")),
    ]
    blobs = connection.execute("SELECT count(*) FROM builder.blobs").fetchone()
    assert blobs == (2,)


def test_snapshot_numbers_increase_and_note_is_limited(
    connection: Connection, drafts: DraftStore, site: SiteRef
) -> None:
    store = VersionStore(connection)
    run_id = uuid.uuid4()
    first = store.snapshot(site, "x" * 400, run_id=run_id)
    second = store.snapshot(site)
    assert (first.number, second.number) == (1, 2)
    assert len(first.note) == 300
    assert first.run_id == run_id
    assert numbers(store, site) == [2, 1]
    assert (second.file_count, second.total_size) == (0, 0)


def test_get_version_rejects_unknown_id(connection: Connection, site: SiteRef) -> None:
    store = VersionStore(connection)
    with pytest.raises(SiteError, match="Nie ma takiej wersji"):
        store.get_version(site, uuid.uuid4())
    with pytest.raises(SiteError, match="Nie ma takiej wersji"):
        store.manifest(site, uuid.uuid4())


def test_snapshot_of_unknown_site_fails(connection: Connection, user_id: uuid.UUID) -> None:
    ghost = SiteRef(uuid.uuid4(), user_id, "duch")
    with pytest.raises(SiteError, match="nie istnieje"):
        VersionStore(connection).snapshot(ghost)


def test_oldest_versions_are_removed_above_limit(connection: Connection, site: SiteRef) -> None:
    store = VersionStore(connection)
    for _ in range(52):
        store.snapshot(site)
    assert numbers(store, site) == list(range(52, 2, -1))


def test_deployed_versions_are_never_removed(connection: Connection, site: SiteRef) -> None:
    store = versions_with_limit(connection, 3)
    first = store.snapshot(site)
    deploy(connection, site, first)
    for _ in range(5):
        store.snapshot(site)
    assert numbers(store, site) == [6, 5, 1]
    assert store.is_protected(first.id)
    assert not store.is_protected(store.list_versions(site)[0].id)


def test_versions_may_exceed_limit_when_all_are_deployed(
    connection: Connection, site: SiteRef
) -> None:
    store = versions_with_limit(connection, 2)
    for _ in range(3):
        deploy(connection, site, store.snapshot(site))
    store.snapshot(site)
    assert numbers(store, site) == [4, 3, 2, 1]


def test_restore_replaces_draft_and_saves_current_state(
    connection: Connection, drafts: DraftStore, site: SiteRef
) -> None:
    store = VersionStore(connection)
    drafts.write_text(site, "index.html", "stara")
    drafts.write_text(site, "stary.css", "a{}")
    original = store.snapshot(site, "pierwsza")
    drafts.write_text(site, "index.html", "nowa")
    drafts.delete_file(site, "stary.css")
    drafts.write_text(site, "nowy.css", "b{}")
    blobs_before = connection.execute("SELECT count(*) FROM builder.blobs").fetchone()
    safety = store.restore(site, original.id, "agent")
    assert safety.note == "Przed przywróceniem wersji 1"
    assert safety.created_by == "agent"
    assert [entry.path for entry in drafts.list_files(site)] == ["index.html", "stary.css"]
    assert drafts.read_text(site, "index.html") == "stara"
    assert connection.execute("SELECT count(*) FROM builder.blobs").fetchone() == blobs_before
    assert [entry.path for entry in store.manifest(site, safety.id)] == [
        "index.html",
        "nowy.css",
    ]


def test_restore_keeps_target_version_when_it_is_the_oldest(
    connection: Connection, drafts: DraftStore, site: SiteRef
) -> None:
    store = versions_with_limit(connection, 2)
    drafts.write_text(site, "index.html", "pierwsza")
    oldest = store.snapshot(site)
    drafts.write_text(site, "index.html", "druga")
    store.snapshot(site)
    store.restore(site, oldest.id)
    assert numbers(store, site) == [3, 1]
    assert drafts.read_text(site, "index.html") == "pierwsza"


def test_restore_unknown_version_changes_nothing(
    connection: Connection, drafts: DraftStore, site: SiteRef
) -> None:
    store = VersionStore(connection)
    drafts.write_text(site, "index.html", "x")
    with pytest.raises(SiteError, match="Nie ma takiej wersji"):
        store.restore(site, uuid.uuid4())
    assert numbers(store, site) == []
    assert [entry.path for entry in drafts.list_files(site)] == ["index.html"]


def test_restore_moves_site_updated_at_forward(
    connection: Connection, drafts: DraftStore, site: SiteRef
) -> None:
    store = VersionStore(connection)
    drafts.write_text(site, "index.html", "x")
    version = store.snapshot(site)
    before = connection.execute(
        "SELECT updated_at FROM builder.sites WHERE id = %s", (site.id,)
    ).fetchone()
    store.restore(site, version.id)
    after = connection.execute(
        "SELECT updated_at FROM builder.sites WHERE id = %s", (site.id,)
    ).fetchone()
    assert before is not None
    assert after is not None
    assert before[0] < after[0]

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
