# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/cloud-api/tests/test_favorites.py
# Responsibility:   Tests the favorites, name search and file id lookup routes.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-10
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Ulubione, wyszukiwanie po nazwie i odczyt po ``file_id`` na lokalnym Nextcloud."""

from fastapi.testclient import TestClient

from support.tokens import bearer

BASE = "/api/cloud/v1"
OWNER = "0b6c2d1e-7f8a-4b9c-8d0e-1f2a3b4c5d6e"
OTHER = "5a4b3c2d-1e0f-4a9b-8c7d-6e5f4a3b2c1d"


def writer(sub: str = OWNER) -> dict[str, str]:
    return bearer(scope="nexus.cloud.read nexus.cloud.write", sub=sub)


def put(client: TestClient, path: str, sub: str = OWNER) -> int:
    reply = client.put(
        f"{BASE}/files/content", params={"path": path}, content=b"x", headers=writer(sub)
    )
    assert reply.status_code == 201, reply.text
    file_id: int = reply.json()["file_id"]
    return file_id


def test_favorites_round_trip(api_client: TestClient) -> None:
    first = put(api_client, "/Raport.pdf")
    put(api_client, "/other.txt")
    assert api_client.put(f"{BASE}/favorites/{first}", headers=writer()).status_code == 204
    listed = api_client.get(f"{BASE}/favorites", headers=writer()).json()
    assert [item["path"] for item in listed] == ["/Raport.pdf"]
    assert listed[0]["favorite"] is True
    assert api_client.delete(f"{BASE}/favorites/{first}", headers=writer()).status_code == 204
    assert api_client.get(f"{BASE}/favorites", headers=writer()).json() == []


def test_foreign_file_id_is_not_found(api_client: TestClient) -> None:
    foreign = put(api_client, "/secret.txt", sub=OTHER)
    put(api_client, "/mine.txt")
    reply = api_client.put(f"{BASE}/favorites/{foreign}", headers=writer())
    assert reply.status_code == 404
    info = api_client.get(f"{BASE}/files/info", params={"file_id": foreign}, headers=writer())
    assert info.status_code == 404


def test_info_by_file_id(api_client: TestClient) -> None:
    file_id = put(api_client, "/notes.txt")
    info = api_client.get(f"{BASE}/files/info", params={"file_id": file_id}, headers=writer())
    assert info.status_code == 200, info.text
    assert info.json()["path"] == "/notes.txt"
    neither = api_client.get(f"{BASE}/files/info", headers=writer())
    assert neither.status_code == 400


def test_search_by_name_pages(api_client: TestClient) -> None:
    api_client.post(f"{BASE}/folders", json={"path": "/Raporty"}, headers=writer())
    for name in ("raport-1.txt", "RAPORT-2.txt", "notatka.txt"):
        put(api_client, f"/Raporty/{name}")
    put(api_client, "/raport-x.txt", sub=OTHER)
    first = api_client.get(
        f"{BASE}/search", params={"q": "raport", "limit": 2}, headers=writer()
    ).json()
    assert len(first["items"]) == 2
    assert first["next_cursor"] is not None
    rest = api_client.get(
        f"{BASE}/search",
        params={"q": "raport", "limit": 2, "cursor": first["next_cursor"]},
        headers=writer(),
    ).json()
    names = {item["name"] for item in first["items"] + rest["items"]}
    assert names == {"Raporty", "raport-1.txt", "RAPORT-2.txt"}
    assert rest["next_cursor"] is None
    literal = api_client.get(f"{BASE}/search", params={"q": "%"}, headers=writer()).json()
    assert literal["items"] == []


# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
