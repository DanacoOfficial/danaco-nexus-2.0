# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/cloud-api/tests/test_archive.py
# Responsibility:   Tests the ZIP archive download route of the account drive.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-10
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Archiwum ZIP zaznaczonych plików na lokalnym Nextcloud."""

import io
import zipfile

import pytest
from fastapi.testclient import TestClient

from nexus_cloud.api import archive
from support.tokens import bearer

BASE = "/api/cloud/v1"
ACCOUNT = "6b7c8d9e-0f1a-4b2c-9d3e-4f5a6b7c8d9e"


def writer() -> dict[str, str]:
    return bearer(scope="nexus.cloud.read nexus.cloud.write", sub=ACCOUNT)


def put(client: TestClient, path: str, content: bytes) -> None:
    reply = client.put(
        f"{BASE}/files/content", params={"path": path}, content=content, headers=writer()
    )
    assert reply.status_code == 201, reply.text


def prepare(client: TestClient) -> None:
    for folder in ("/docs", "/docs/raporty"):
        client.post(f"{BASE}/folders", json={"path": folder}, headers=writer())
    put(client, "/docs/a.txt", b"alfa")
    put(client, "/docs/raporty/b.txt", b"beta" * 1000)
    put(client, "/notatka.md", b"# notatka")


def test_archive_keeps_relative_names(api_client: TestClient) -> None:
    prepare(api_client)
    reply = api_client.post(
        f"{BASE}/files/archive", json={"paths": ["/docs", "/notatka.md"]}, headers=writer()
    )
    assert reply.status_code == 200, reply.text
    assert reply.headers["content-type"] == "application/zip"
    assert "pliki.zip" in reply.headers["content-disposition"]
    with zipfile.ZipFile(io.BytesIO(reply.content)) as opened:
        assert opened.testzip() is None
        assert opened.namelist() == ["docs/a.txt", "docs/raporty/b.txt", "notatka.md"]
        assert opened.read("docs/raporty/b.txt") == b"beta" * 1000


def test_single_folder_names_the_archive(api_client: TestClient) -> None:
    prepare(api_client)
    reply = api_client.post(
        f"{BASE}/files/archive", json={"paths": ["/docs/raporty"]}, headers=writer()
    )
    assert reply.status_code == 200, reply.text
    assert "raporty.zip" in reply.headers["content-disposition"]
    with zipfile.ZipFile(io.BytesIO(reply.content)) as opened:
        assert opened.namelist() == ["raporty/b.txt"]


def test_archive_limits(api_client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    prepare(api_client)
    monkeypatch.setattr(archive, "ZIP_MAX_BYTES", 100)
    too_big = api_client.post(f"{BASE}/files/archive", json={"paths": ["/docs"]}, headers=writer())
    assert too_big.status_code == 413
    assert too_big.json()["max_bytes"] == 100
    monkeypatch.setattr(archive, "ZIP_MAX_BYTES", 10**9)
    monkeypatch.setattr(archive, "ZIP_MAX_ITEMS", 1)
    too_many = api_client.post(f"{BASE}/files/archive", json={"paths": ["/docs"]}, headers=writer())
    assert too_many.status_code == 422
    missing = api_client.post(f"{BASE}/files/archive", json={"paths": ["/brak"]}, headers=writer())
    assert missing.status_code == 404
    empty = api_client.post(f"{BASE}/files/archive", json={"paths": []}, headers=writer())
    assert empty.status_code == 422


# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
