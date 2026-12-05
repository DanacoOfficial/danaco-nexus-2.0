# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           tests/integration/ai/builder/test_storage_drafts.py
# Responsibility:   Implements test_storage_drafts.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
import uuid
from datetime import datetime
from pathlib import Path
from typing import cast

import pytest
from nexus_builder_api.storage.connection import Connection
from nexus_builder_api.storage.drafts import DraftStore
from nexus_builder_api.storage.sites import SiteRef, create_site, find_site
from nexus_builder_domain.storage.blobs import BlobStore
from nexus_builder_domain.storage.errors import SiteError
from nexus_builder_domain.storage.limits import MEGABYTE, SiteLimits


@pytest.fixture
def blobs(blob_store: Path) -> BlobStore:
    return BlobStore(blob_store)


@pytest.fixture
def site(connection: Connection, user_id: uuid.UUID) -> SiteRef:
    return create_site(connection, user_id, "kawiarnia", "Kawiarnia")


@pytest.fixture
def drafts(connection: Connection, blobs: BlobStore) -> DraftStore:
    return DraftStore(connection, blobs, SiteLimits(max_site_bytes=1 * MEGABYTE))


def test_create_site_normalizes_and_finds_by_address(
    connection: Connection, user_id: uuid.UUID
) -> None:
    created = create_site(connection, user_id, " Sklep-1 ", "  Sklep  ", kind="site_kit")
    assert created.address == "sklep-1"
    assert find_site(connection, "SKLEP-1") == created
    row = connection.execute(
        "SELECT title, kind FROM builder.sites WHERE id = %s", (created.id,)
    ).fetchone()
    assert row == ("Sklep", "site_kit")


def test_create_site_rejects_taken_address_and_unknown_kind(
    connection: Connection, user_id: uuid.UUID, site: SiteRef
) -> None:
    with pytest.raises(SiteError, match="już istnieje"):
        create_site(connection, user_id, "kawiarnia", "Druga")
    with pytest.raises(SiteError, match="Nieznany rodzaj"):
        create_site(connection, user_id, "inna", "Inna", kind="blog")
    assert find_site(connection, "kawiarnia") == site


def test_find_site_hides_other_accounts(
    connection: Connection, site: SiteRef, schema_database: object
) -> None:
    connection.execute("SELECT set_config('app.sub', %s, true)", (str(uuid.uuid4()),))
    with pytest.raises(SiteError, match="nie istnieje"):
        find_site(connection, "kawiarnia")
    assert site.address == "kawiarnia"


def test_write_and_read_text_roundtrip(drafts: DraftStore, site: SiteRef) -> None:
    entry = drafts.write_text(site, "./index.html", "<h1>Cześć</h1>")
    assert entry.path == "index.html"
    assert entry.size == len("<h1>Cześć</h1>".encode())
    assert drafts.read_text(site, "index.html") == "<h1>Cześć</h1>"
    assert drafts.read_file(site, "index.html") == "<h1>Cześć</h1>".encode()


def test_rewriting_file_replaces_content_and_keeps_count(drafts: DraftStore, site: SiteRef) -> None:
    drafts.write_text(site, "index.html", "jeden")
    drafts.write_text(site, "index.html", "dwa")
    assert drafts.read_text(site, "index.html") == "dwa"
    assert drafts.usage(site) == (3, 1)


def test_list_files_and_usage(drafts: DraftStore, site: SiteRef) -> None:
    drafts.write_text(site, "index.html", "abc")
    drafts.write_file(site, "img/logo.png", b"\x89PNG")
    assert [entry.path for entry in drafts.list_files(site)] == ["img/logo.png", "index.html"]
    assert drafts.usage(site) == (7, 2)


def test_same_content_shares_one_blob_row(
    connection: Connection, drafts: DraftStore, site: SiteRef
) -> None:
    drafts.write_text(site, "a.txt", "tresc")
    drafts.write_text(site, "b.txt", "tresc")
    rows = connection.execute("SELECT count(*), min(media_type) FROM builder.blobs").fetchone()
    assert rows == (1, "text/plain")


def test_rewriting_content_clears_orphan_mark(
    connection: Connection, drafts: DraftStore, site: SiteRef
) -> None:
    entry = drafts.write_text(site, "a.txt", "tresc")
    connection.execute("UPDATE builder.blobs SET orphaned_at = now()")
    drafts.write_text(site, "b.txt", "tresc")
    row = connection.execute(
        "SELECT orphaned_at FROM builder.blobs WHERE sha256 = %s", (entry.sha256,)
    ).fetchone()
    assert row == (None,)


def test_write_rejects_bad_paths_and_types(drafts: DraftStore, site: SiteRef) -> None:
    with pytest.raises(SiteError, match="Nieprawidłowa ścieżka"):
        drafts.write_text(site, "../x.html", "x")
    with pytest.raises(SiteError, match="Niedozwolony typ"):
        drafts.write_text(site, "skrypt.php", "<?php ?>")
    with pytest.raises(SiteError, match="tekstową zapisuj"):
        drafts.write_text(site, "img/a.png", "x")


def test_write_enforces_size_limits(
    drafts: DraftStore, connection: Connection, site: SiteRef
) -> None:
    with pytest.raises(SiteError, match="limit 2 MB"):
        drafts.write_text(site, "duzy.html", "0" * (2 * MEGABYTE + 1))
    small = DraftStore(connection, drafts.blobs, SiteLimits(max_file_bytes=10))
    with pytest.raises(SiteError, match="Plik jest zbyt duży"):
        small.write_file(site, "duzy.png", b"0" * 11)
    small.write_file(site, "ok.png", b"0" * 10)


def test_write_enforces_site_size_limit_counting_replaced_file(
    drafts: DraftStore, site: SiteRef
) -> None:
    drafts.write_file(site, "a.png", b"0" * 700_000)
    with pytest.raises(SiteError, match=r"limit rozmiaru strony \(1 MB\)"):
        drafts.write_file(site, "b.png", b"1" * 400_000)
    drafts.write_file(site, "a.png", b"2" * 1_000_000)
    assert drafts.usage(site) == (1_000_000, 1)


def test_write_enforces_file_count_limit(
    connection: Connection, blobs: BlobStore, site: SiteRef
) -> None:
    drafts = DraftStore(connection, blobs, SiteLimits(max_files=2))
    drafts.write_text(site, "a.txt", "a")
    drafts.write_text(site, "b.txt", "b")
    with pytest.raises(SiteError, match="już 2 plików"):
        drafts.write_text(site, "c.txt", "c")
    drafts.write_text(site, "a.txt", "zmiana")


def test_file_cannot_be_placed_inside_file(drafts: DraftStore, site: SiteRef) -> None:
    drafts.write_text(site, "a.txt", "x")
    with pytest.raises(SiteError, match="koliduje"):
        drafts.write_text(site, "a.txt/b.txt", "y")


def test_file_cannot_replace_directory(drafts: DraftStore, site: SiteRef) -> None:
    drafts.write_text(site, "a.css/b.css", "x")
    with pytest.raises(SiteError, match="koliduje"):
        drafts.write_text(site, "a.css", "y")
    drafts.write_text(site, "a.css2/b.css", "z")
    assert [entry.path for entry in drafts.list_files(site)] == ["a.css/b.css", "a.css2/b.css"]


def test_delete_file_and_missing_file(drafts: DraftStore, site: SiteRef) -> None:
    drafts.write_text(site, "a.txt", "a")
    drafts.delete_file(site, "a.txt")
    assert drafts.list_files(site) == []
    with pytest.raises(SiteError, match="nie istnieje"):
        drafts.delete_file(site, "a.txt")
    with pytest.raises(SiteError, match="nie istnieje"):
        drafts.read_file(site, "a.txt")


def test_read_text_rejects_binary_and_missing_blob(
    drafts: DraftStore, blobs: BlobStore, site: SiteRef
) -> None:
    entry = drafts.write_file(site, "img/a.png", b"\x89PNG")
    with pytest.raises(SiteError, match="nie jest plikiem tekstowym"):
        drafts.read_text(site, "img/a.png")
    blobs.delete(site.user_id, entry.sha256)
    with pytest.raises(SiteError, match="niedostępna"):
        drafts.read_file(site, "img/a.png")


def test_write_to_unknown_site_fails(drafts: DraftStore, user_id: uuid.UUID) -> None:
    ghost = SiteRef(uuid.uuid4(), user_id, "duch")
    with pytest.raises(SiteError, match="nie istnieje"):
        drafts.write_text(ghost, "a.txt", "a")


def test_changes_move_site_updated_at_forward(
    connection: Connection, drafts: DraftStore, site: SiteRef
) -> None:
    def updated_at() -> datetime:
        row = connection.execute(
            "SELECT updated_at FROM builder.sites WHERE id = %s", (site.id,)
        ).fetchone()
        assert row is not None
        return cast(datetime, row[0])

    created = updated_at()
    drafts.write_text(site, "a.txt", "a")
    written = updated_at()
    drafts.delete_file(site, "a.txt")
    assert created < written < updated_at()

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
