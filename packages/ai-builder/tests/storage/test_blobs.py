# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/ai-builder/tests/storage/test_blobs.py
# Responsibility:   Implements test_blobs.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
import hashlib
import uuid
from pathlib import Path

import pytest
from nexus_builder_domain.storage.blobs import BlobNotFoundError, BlobStore, digest_of

CONTENT = "<h1>Cześć</h1>".encode()
USER = uuid.UUID("11111111-1111-1111-1111-111111111111")
OTHER = uuid.UUID("22222222-2222-2222-2222-222222222222")


@pytest.fixture
def store(tmp_path: Path) -> BlobStore:
    return BlobStore(tmp_path / "blobs")


def test_put_stores_content_under_content_address(store: BlobStore) -> None:
    stored = store.put(USER, CONTENT)
    name = hashlib.sha256(CONTENT).hexdigest()
    assert stored.sha256.hex() == name
    assert stored.size == len(CONTENT)
    expected = store.root / str(USER) / name[:2] / name[2:4] / name
    assert store.path_for(USER, stored.sha256) == expected
    assert store.read(USER, stored.sha256) == CONTENT
    assert store.exists(USER, stored.sha256)


def test_put_does_not_rewrite_existing_blob(store: BlobStore) -> None:
    stored = store.put(USER, b"abc")
    path = store.path_for(USER, stored.sha256)
    before = path.stat().st_ino
    store.put(USER, b"abc")
    assert path.stat().st_ino == before


def test_put_repairs_blob_with_wrong_size(store: BlobStore) -> None:
    stored = store.put(USER, b"abc")
    path = store.path_for(USER, stored.sha256)
    path.write_bytes(b"x")
    store.put(USER, b"abc")
    assert path.read_bytes() == b"abc"


def test_put_leaves_no_temporary_files(store: BlobStore) -> None:
    store.put(USER, b"abc")
    names = [path.name for path in (store.root / str(USER)).rglob("*") if path.is_file()]
    assert names == [hashlib.sha256(b"abc").hexdigest()]


def test_failed_write_removes_temporary_file(
    store: BlobStore, monkeypatch: pytest.MonkeyPatch
) -> None:
    def fail(*_: object) -> None:
        raise OSError("dysk pełny")

    monkeypatch.setattr("os.replace", fail)
    with pytest.raises(OSError, match="dysk pełny"):
        store.put(USER, b"abc")
    assert [path for path in store.root.rglob("*") if path.is_file()] == []


def test_blobs_are_isolated_between_accounts(store: BlobStore) -> None:
    stored = store.put(USER, b"abc")
    assert not store.exists(OTHER, stored.sha256)
    with pytest.raises(BlobNotFoundError):
        store.read(OTHER, stored.sha256)
    store.put(OTHER, b"abc")
    assert store.path_for(USER, stored.sha256) != store.path_for(OTHER, stored.sha256)


def test_delete_removes_file_and_empty_directories(store: BlobStore) -> None:
    stored = store.put(USER, b"abc")
    assert store.delete(USER, stored.sha256) is True
    assert not store.path_for(USER, stored.sha256).parent.parent.exists()
    assert store.user_directory(USER).is_dir()
    assert store.delete(USER, stored.sha256) is False


def test_delete_keeps_directory_shared_with_other_blob(store: BlobStore) -> None:
    first = store.put(USER, b"abc")
    sibling = store.user_directory(USER) / first.sha256.hex()[:2] / "zachowany"
    sibling.parent.mkdir(parents=True, exist_ok=True)
    sibling.write_bytes(b"x")
    store.delete(USER, first.sha256)
    assert sibling.is_file()


def test_delete_user_removes_whole_directory(store: BlobStore) -> None:
    store.put(USER, b"abc")
    kept = store.put(OTHER, b"abc")
    store.delete_user(USER)
    assert not store.user_directory(USER).exists()
    assert store.exists(OTHER, kept.sha256)
    store.delete_user(USER)


def test_iter_files_lists_only_blobs(store: BlobStore) -> None:
    first, second = store.put(USER, b"a"), store.put(USER, b"b")
    store.path_for(USER, first.sha256).with_name(".write-x").write_bytes(b"t")
    listed = {digest: path for digest, path in store.iter_files(USER)}
    assert set(listed) == {first.sha256, second.sha256}
    assert listed[first.sha256] == store.path_for(USER, first.sha256)
    assert list(store.iter_files(OTHER)) == []


def test_digest_must_have_32_bytes(store: BlobStore) -> None:
    with pytest.raises(ValueError, match="32 bajty"):
        store.path_for(USER, b"krotka")
    assert len(digest_of(b"")) == 32


def test_iter_users_lists_account_directories(store: BlobStore) -> None:
    assert list(store.iter_users()) == []
    store.put(USER, b"a")
    store.put(OTHER, b"a")
    (store.root / "nie-konto").mkdir()
    assert sorted(store.iter_users()) == [USER, OTHER]

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
