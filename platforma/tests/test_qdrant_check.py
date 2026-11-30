# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
"""Ustalenia kontroli `qdrant` na jednej prawdziwej instancji: zakres, termin, prawa klucza, błędy."""

from __future__ import annotations

import base64
import json
import os
from collections.abc import Iterator
from pathlib import Path

import pytest

from qdrant_helpers import binary, create_collection, free_port, qdrant_instance
from server import secrets_write
from server.qdrant_check import check
from server.qdrant_client import QdrantError, list_collections, request
from server.qdrant_tokens import admin_key_path, build_jwt, create_admin_key, read_admin_key
from server.secrets_check import czy_zgodne
from server.secrets_manifest import KATALOG_SRODOWISKA, znajdz
from services.registry import wczytaj_rejestr

pytestmark = pytest.mark.skipif(binary() is None, reason="brak programu qdrant")
REGISTRY = wczytaj_rejestr()
FAR_FUTURE = 4102444800
NOW = 1_800_000_000


def _unsigned_token(claims: dict[str, object]) -> str:
    raw = json.dumps(claims, separators=(",", ":"), sort_keys=True).encode()
    return f"e30.{base64.urlsafe_b64encode(raw).rstrip(b'=').decode('ascii')}.c2ln"


class Instance:
    def __init__(self, root: Path, port: int, key: str) -> None:
        self.root, self.port, self.key = root, port, key

    def put_token(self, token: str) -> None:
        secret = znajdz(REGISTRY, "test", "memory", "qdrant-token")
        assert secret is not None
        path = secret.sciezka(self.root)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(token, encoding="utf-8")

    def write_token(self, collections: list[str], expires: int = FAR_FUTURE) -> None:
        self.put_token(build_jwt(self.key, collections, expires))

    def messages(self, now: float = NOW) -> list[str]:
        results = check(REGISTRY, self.root, ["staging"], {"staging": self.port}, now=now)
        return [f"{r.poziom}: {r.komunikat}" for r in results]


@pytest.fixture
def instance(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Iterator[Instance]:
    monkeypatch.setattr(secrets_write, "ustaw_wlasciciela", lambda descriptor, account: None)
    for directory in KATALOG_SRODOWISKA.values():
        (tmp_path / directory / "memory").mkdir(parents=True)
    (tmp_path / "staging" / "shared").mkdir(parents=True, exist_ok=True)
    create_admin_key(admin_key_path(tmp_path, "staging"))
    key = read_admin_key(admin_key_path(tmp_path, "staging"))
    with qdrant_instance("staging", key) as port:
        create_collection(port, key, "test_memory_notes")
        yield Instance(tmp_path, port, key)


def test_token_without_expiry_is_warned(instance: Instance) -> None:
    claims = {"access": [{"collection": "test_memory_notes", "access": "rw"}]}
    instance.put_token(_unsigned_token(claims))
    assert any("bez terminu ważności" in line for line in instance.messages())


def test_expired_token_is_error(instance: Instance) -> None:
    instance.write_token(["test_memory_notes"], expires=NOW - 10)
    assert any(line.startswith("blad:") and "wygasł" in line for line in instance.messages())


def test_token_close_to_expiry_is_warned(instance: Instance) -> None:
    instance.write_token(["test_memory_notes"], expires=NOW + 5 * 86400)
    assert any("wygasa za 5 dni" in line for line in instance.messages())


def test_token_without_collections_is_error(instance: Instance) -> None:
    instance.write_token([])
    assert any("nie wymienia kolekcji" in line for line in instance.messages())


def test_token_signed_with_other_key_is_rejected_on_own_collections(instance: Instance) -> None:
    instance.put_token(build_jwt("inny-klucz", ["test_memory_notes"], FAR_FUTURE))
    assert any("odrzucony na własnych kolekcjach" in line for line in instance.messages())


def test_unreadable_token_is_error(instance: Instance) -> None:
    instance.put_token("nie-jwt")
    assert any("token nie do odczytu" in line for line in instance.messages())


def test_admin_key_with_wide_permissions_is_error(instance: Instance) -> None:
    os.chmod(admin_key_path(instance.root, "staging"), 0o644)
    assert any("wymagane 0600" in line for line in instance.messages())


def test_missing_admin_key_is_error(instance: Instance) -> None:
    admin_key_path(instance.root, "staging").unlink()
    messages = instance.messages()
    assert any(line.startswith("blad:") and "nie do odczytu" in line for line in messages)


def test_wrong_admin_key_is_error(instance: Instance) -> None:
    admin_key_path(instance.root, "staging").write_text("inny-klucz\n", encoding="utf-8")
    os.chmod(admin_key_path(instance.root, "staging"), 0o600)
    assert any("z kluczem API odpowiada HTTP" in line for line in instance.messages())


def test_other_instance_accepting_token_is_error(instance: Instance) -> None:
    instance.write_token(["test_memory_notes"])
    with qdrant_instance("production", None) as open_port:
        results = check(
            REGISTRY,
            instance.root,
            ["staging"],
            {"staging": instance.port, "production": open_port},
            now=NOW,
        )
    assert not czy_zgodne(results)
    assert any("instancja production przyjmuje token" in r.komunikat for r in results)


def test_other_instance_down_is_only_a_warning(instance: Instance) -> None:
    instance.write_token(["test_memory_notes"])
    results = check(
        REGISTRY,
        instance.root,
        ["staging"],
        {"staging": instance.port, "production": free_port()},
        now=NOW,
    )
    assert czy_zgodne(results)
    assert any("nie sprawdzono instancji production" in r.komunikat for r in results)


def test_client_reports_unexpected_collection_list_and_non_json(instance: Instance) -> None:
    with pytest.raises(QdrantError, match="HTTP 401"):
        list_collections(instance.port, "zly-klucz")
    status, content = request(instance.port, "/", instance.key)
    assert status == 200 and isinstance(content, dict)
    assert request(instance.port, "/metrics", instance.key)[1] is None
