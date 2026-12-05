# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/platform-server/tests/test_qdrant_tokens.py
# Responsibility:   Implements test_qdrant_tokens.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Klucz administratora, JWT i wybór kolekcji tokenu `memory` bez uruchamiania Qdranta."""

from __future__ import annotations

import base64
import hashlib
import hmac
import json
import stat
from pathlib import Path

import pytest

from platform_server import qdrant, secrets_write
from platform_server.qdrant_tokens import (
    admin_key_path,
    build_jwt,
    collection_prefix,
    components_with_qdrant,
    create_admin_key,
    instance_of,
    issue_token,
    jwt_claims,
    read_admin_key,
    token_collections,
)
from platform_server.registry import wczytaj_rejestr
from platform_server.secrets_manifest import KATALOG_SRODOWISKA
from platform_server.secrets_write import BladSekretu

REGISTRY = wczytaj_rejestr()


@pytest.fixture(autouse=True)
def _no_chown(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(secrets_write, "ustaw_wlasciciela", lambda descriptor, account: None)


def test_only_memory_has_qdrant_token() -> None:
    assert components_with_qdrant(REGISTRY) == ["memory"]


@pytest.mark.parametrize(
    ("environment", "prefix", "instance"),
    [
        ("produkcja", "nexus_memory_", "production"),
        ("test", "test_memory_", "staging"),
        ("przedsionek", "staging_memory_", "staging"),
    ],
)
def test_collection_prefix_and_instance_follow_environment(
    environment: str, prefix: str, instance: str
) -> None:
    assert collection_prefix(environment, "memory") == prefix
    assert instance_of(environment).name == instance


def test_unknown_environment_is_rejected() -> None:
    with pytest.raises(BladSekretu, match="nieznane środowisko"):
        instance_of("dev")


def test_jwt_has_hs256_signature_and_rw_collections() -> None:
    token = build_jwt("klucz", ["b_memory_x", "a_memory_y"], 2000000000)
    header, body, signature = token.split(".")
    expected = hmac.new(b"klucz", f"{header}.{body}".encode(), hashlib.sha256).digest()
    assert base64.urlsafe_b64decode(signature + "==") == expected
    assert json.loads(base64.urlsafe_b64decode(header + "==")) == {"alg": "HS256", "typ": "JWT"}
    assert jwt_claims(token) == {
        "access": [
            {"collection": "b_memory_x", "access": "rw"},
            {"collection": "a_memory_y", "access": "rw"},
        ],
        "exp": 2000000000,
    }


@pytest.mark.parametrize("token", ["a.b", "a.%%%.c", "a.bnVsbA.c"])
def test_malformed_token_is_rejected_on_read(token: str) -> None:
    with pytest.raises(BladSekretu):
        jwt_claims(token)


def test_token_collections_are_prefixed_existing_and_explicit() -> None:
    chosen = token_collections(
        ["test_memory_a", "nexus_memory_b"], "test_memory_", ["test_memory_c"]
    )
    assert chosen == ["test_memory_a", "test_memory_c"]


@pytest.mark.parametrize("name", ["nexus_memory_c", "test_memory_a/../x", "test_memory_a b"])
def test_explicit_name_needs_prefix_and_name_characters(name: str) -> None:
    with pytest.raises(BladSekretu, match="musi zaczynać się"):
        token_collections([], "test_memory_", [name])


def test_no_collections_is_error_with_hint() -> None:
    with pytest.raises(BladSekretu, match="--collection"):
        token_collections(["nexus_memory_b"], "test_memory_", [])


def test_admin_key_is_0600_and_never_overwritten(tmp_path: Path) -> None:
    (tmp_path / "staging" / "shared").mkdir(parents=True)
    path = admin_key_path(tmp_path, "staging")
    create_admin_key(path)
    assert stat.S_IMODE(path.stat().st_mode) == 0o600
    assert len(read_admin_key(path)) >= 48
    with pytest.raises(BladSekretu, match="już istnieje"):
        create_admin_key(path)


def test_missing_or_empty_key_is_error(tmp_path: Path) -> None:
    with pytest.raises(BladSekretu, match="nie do odczytu"):
        read_admin_key(tmp_path / "brak")
    empty = tmp_path / "pusty"
    empty.write_text("\n", encoding="utf-8")
    with pytest.raises(BladSekretu, match="pusty"):
        read_admin_key(empty)


def test_issue_requires_component_with_qdrant(tmp_path: Path) -> None:
    with pytest.raises(BladSekretu, match="nie ma tokenu Qdranta"):
        issue_token(REGISTRY, tmp_path, "test", "home")


def test_issue_without_running_instance_is_error(tmp_path: Path) -> None:
    for directory in KATALOG_SRODOWISKA.values():
        (tmp_path / directory / "memory").mkdir(parents=True)
    (tmp_path / "staging" / "shared").mkdir(parents=True, exist_ok=True)
    create_admin_key(admin_key_path(tmp_path, "staging"))
    with pytest.raises(BladSekretu, match="nie odpowiada"):
        issue_token(REGISTRY, tmp_path, "test", "memory", port=1)


def test_command_reports_error_with_exit_code_2(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert qdrant.main(["--root", str(tmp_path), "key", "create", "staging"]) == 2
    assert "BŁĄD" in capsys.readouterr().err


def test_key_create_writes_key_and_never_prints_it(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    (tmp_path / "production" / "shared").mkdir(parents=True)
    assert qdrant.main(["--root", str(tmp_path), "key", "create", "production"]) == 0
    key = read_admin_key(admin_key_path(tmp_path, "production"))
    assert key not in capsys.readouterr().out

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
