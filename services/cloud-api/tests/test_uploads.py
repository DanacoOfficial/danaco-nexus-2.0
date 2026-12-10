# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/cloud-api/tests/test_uploads.py
# Responsibility:   Tests the chunked upload routes of the account drive.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-10
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Przesyłanie kawałkami na prawdziwym PostgreSQL, Valkey, clamd i lokalnym Nextcloud."""

from datetime import timedelta
from typing import Any

import pytest
from fastapi.testclient import TestClient

from nexus_cloud.api.uploads import MAX_CHUNKS, MAX_FILE_BYTES, MIN_CHUNK
from nexus_cloud.files import uploads as upload_sessions
from support.fake_nextcloud import FakeNextcloud
from support.tokens import bearer

BASE = "/api/cloud/v1"
OWNER = "0b6c2d1e-7f8a-4b9c-8d0e-1f2a3b4c5d6e"
OTHER = "5a4b3c2d-1e0f-4a9b-8c7d-6e5f4a3b2c1d"
BOTH = "nexus.cloud.read nexus.cloud.write"
CONTENT = bytes(range(256)) * ((2 * MIN_CHUNK + 1024) // 256)


def writer(sub: str = OWNER) -> dict[str, str]:
    return bearer(scope=BOTH, sub=sub)


def start(client: TestClient, size: int = len(CONTENT), path: str = "/big.bin") -> Any:
    return client.post(
        f"{BASE}/uploads",
        json={"path": path, "size": size, "chunk_size": MIN_CHUNK},
        headers=writer(),
    )


def chunk(client: TestClient, upload_id: str, number: int, content: bytes) -> Any:
    return client.put(
        f"{BASE}/uploads/{upload_id}/chunks/{number}", content=content, headers=writer()
    )


def part(number: int) -> bytes:
    return CONTENT[(number - 1) * MIN_CHUNK : number * MIN_CHUNK]


def test_chunked_upload_resumes_and_completes(
    api_client: TestClient, nextcloud: FakeNextcloud
) -> None:
    started = start(api_client)
    assert started.status_code == 201, started.text
    session = started.json()
    upload_id = session["upload_id"]
    assert session["chunk_count"] == 3
    assert session["received"] == []
    assert chunk(api_client, upload_id, 1, part(1)).status_code == 204
    assert chunk(api_client, upload_id, 3, part(3)).status_code == 204
    state = api_client.get(f"{BASE}/uploads/{upload_id}", headers=writer())
    assert state.json()["received"] == [1, 3]
    early = api_client.post(
        f"{BASE}/uploads/{upload_id}/complete", json={"size": len(CONTENT)}, headers=writer()
    )
    assert early.status_code == 409
    assert "2" in early.json()["detail"]
    assert chunk(api_client, upload_id, 2, part(2)).status_code == 204
    wrong_size = api_client.post(
        f"{BASE}/uploads/{upload_id}/complete", json={"size": 1}, headers=writer()
    )
    assert wrong_size.status_code == 422
    done = api_client.post(
        f"{BASE}/uploads/{upload_id}/complete",
        json={"size": len(CONTENT), "mtime": 1_700_000_000},
        headers=writer(),
    )
    assert done.status_code == 201, done.text
    assert done.json()["size_bytes"] == len(CONTENT)
    assert nextcloud.account_files(OWNER)["/big.bin"] == CONTENT
    gone = api_client.get(f"{BASE}/uploads/{upload_id}", headers=writer())
    assert gone.status_code == 404


def test_chunk_rules(api_client: TestClient) -> None:
    upload_id = start(api_client).json()["upload_id"]
    assert chunk(api_client, upload_id, 1, b"short").status_code == 422
    assert chunk(api_client, upload_id, 4, b"x").status_code == 400
    assert chunk(api_client, upload_id, 3, part(3) + b"!").status_code == 422


def test_infected_chunk_is_rejected(api_client: TestClient, nextcloud: FakeNextcloud) -> None:
    infected = b"nexusc" + bytes(MIN_CHUNK - 6)
    upload_id = start(api_client, size=len(infected)).json()["upload_id"]
    reply = chunk(api_client, upload_id, 1, infected)
    assert reply.status_code == 422
    assert reply.json()["type"].endswith("/validation-failed")
    assert nextcloud.accounts[OWNER].uploads[upload_id] == {}


def test_start_checks_size_and_space(api_client: TestClient, nextcloud: FakeNextcloud) -> None:
    too_big = start(api_client, size=MAX_FILE_BYTES + 1)
    assert too_big.status_code == 413
    too_many = start(api_client, size=(MAX_CHUNKS + 1) * MIN_CHUNK)
    assert too_many.status_code == 422
    assert too_many.json()["errors"][0]["pointer"] == "/chunk_size"
    api_client.get(f"{BASE}/files", headers=writer())
    nextcloud.accounts[OWNER].quota = MIN_CHUNK
    over = start(api_client)
    assert over.status_code == 429
    assert over.json()["limit_name"] == "storage.bytes"
    assert over.json()["limit"] == MIN_CHUNK


def test_sessions_belong_to_one_account(api_client: TestClient) -> None:
    upload_id = start(api_client).json()["upload_id"]
    foreign = api_client.get(f"{BASE}/uploads/{upload_id}", headers=writer(OTHER))
    assert foreign.status_code == 404
    missing = api_client.get(
        f"{BASE}/uploads/00000000-0000-4000-8000-000000000000", headers=writer()
    )
    assert missing.status_code == 404


def test_cancel_removes_chunks(api_client: TestClient, nextcloud: FakeNextcloud) -> None:
    upload_id = start(api_client).json()["upload_id"]
    chunk(api_client, upload_id, 1, part(1))
    cancelled = api_client.delete(f"{BASE}/uploads/{upload_id}", headers=writer())
    assert cancelled.status_code == 204
    assert upload_id not in nextcloud.accounts[OWNER].uploads
    again = api_client.delete(f"{BASE}/uploads/{upload_id}", headers=writer())
    assert again.status_code == 404


def test_expired_session_conflicts_and_is_swept(
    api_client: TestClient, nextcloud: FakeNextcloud, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(upload_sessions, "SESSION_LIFETIME", timedelta(seconds=-1))
    upload_id = start(api_client).json()["upload_id"]
    late = chunk(api_client, upload_id, 1, part(1))
    assert late.status_code == 409
    monkeypatch.setattr(upload_sessions, "SESSION_LIFETIME", timedelta(hours=1))
    fresh = start(api_client).json()["upload_id"]
    assert upload_id not in nextcloud.accounts[OWNER].uploads
    assert fresh in nextcloud.accounts[OWNER].uploads


def test_copy_checks_space(api_client: TestClient, nextcloud: FakeNextcloud) -> None:
    api_client.put(
        f"{BASE}/files/content", params={"path": "/a.bin"}, content=b"12345", headers=writer()
    )
    nextcloud.accounts[OWNER].quota = 8
    reply = api_client.post(
        f"{BASE}/files/copy", json={"path": "/a.bin", "new_path": "/b.bin"}, headers=writer()
    )
    assert reply.status_code == 429


# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
