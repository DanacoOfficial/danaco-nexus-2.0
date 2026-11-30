# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
"""Dwie prawdziwe instancje Qdranta (`production` i `staging`): 401 bez klucza, tokeny `memory`, kontrola."""

from __future__ import annotations

from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path

import pytest

from qdrant_helpers import binary, create_collection, free_port, qdrant_instance
from server import qdrant, secrets_write
from server.qdrant_check import check
from server.qdrant_client import request
from server.qdrant_tokens import (
    admin_key_path,
    build_jwt,
    create_admin_key,
    issue_token,
    jwt_claims,
    read_admin_key,
)
from server.secrets_check import czy_zgodne
from server.secrets_manifest import KATALOG_SRODOWISKA, znajdz
from services.registry import wczytaj_rejestr

pytestmark = pytest.mark.skipif(binary() is None, reason="brak programu qdrant")
REGISTRY = wczytaj_rejestr()
COLLECTIONS = {
    ("production", "nexus_memory_notes"),
    ("staging", "test_memory_notes"),
    ("staging", "staging_memory_notes"),
}


@dataclass
class Setup:
    root: Path
    ports: dict[str, int]
    keys: dict[str, str]

    def token(self, environment: str) -> str:
        secret = znajdz(REGISTRY, environment, "memory", "qdrant-token")
        assert secret is not None
        return secret.sciezka(self.root).read_text(encoding="utf-8").strip()


@pytest.fixture
def setup(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Iterator[Setup]:
    monkeypatch.setattr(secrets_write, "ustaw_wlasciciela", lambda descriptor, account: None)
    for directory in KATALOG_SRODOWISKA.values():
        (tmp_path / directory / "memory").mkdir(parents=True)
    for instance in ("production", "staging"):
        (tmp_path / instance / "shared").mkdir(parents=True, exist_ok=True)
        create_admin_key(admin_key_path(tmp_path, instance))
    keys = {
        name: read_admin_key(admin_key_path(tmp_path, name)) for name in ("production", "staging")
    }
    with (
        qdrant_instance("production", keys["production"]) as production,
        qdrant_instance("staging", keys["staging"]) as staging,
    ):
        ports = {"production": production, "staging": staging}
        for instance, name in COLLECTIONS:
            create_collection(ports[instance], keys[instance], name)
        yield Setup(tmp_path, ports, keys)


def _issue_all(setup: Setup) -> None:
    for environment in ("produkcja", "test", "przedsionek"):
        issue_token(
            REGISTRY,
            setup.root,
            environment,
            "memory",
            port=setup.ports["production" if environment == "produkcja" else "staging"],
        )


def test_instances_reject_requests_without_or_with_wrong_key(setup: Setup) -> None:
    for port in setup.ports.values():
        assert request(port, "/collections")[0] == 401
        assert request(port, "/collections", "zly-klucz")[0] == 401


def test_admin_key_sees_collections_of_its_instance(setup: Setup) -> None:
    status, content = request(setup.ports["staging"], "/collections", setup.keys["staging"])
    names = {entry["name"] for entry in content["result"]["collections"]}
    assert status == 200 and names == {"test_memory_notes", "staging_memory_notes"}


def test_memory_token_works_on_own_environment_collection(setup: Setup) -> None:
    _issue_all(setup)
    port = setup.ports["staging"]
    assert request(port, "/collections/test_memory_notes", setup.token("test"))[0] == 200
    assert request(port, "/collections/staging_memory_notes", setup.token("przedsionek"))[0] == 200


def test_test_environment_token_cannot_reach_staging_or_foreign_collections(
    setup: Setup,
) -> None:
    _issue_all(setup)
    port, token = setup.ports["staging"], setup.token("test")
    assert request(port, "/collections/staging_memory_notes", token)[0] == 403
    assert request(port, "/collections/repo_memory_notes", token)[0] == 403
    status, content = request(port, "/collections", token)
    assert status == 200
    assert [entry["name"] for entry in content["result"]["collections"]] == ["test_memory_notes"]


def test_production_token_fails_on_staging_instance_and_back(setup: Setup) -> None:
    _issue_all(setup)
    assert request(setup.ports["staging"], "/collections", setup.token("produkcja"))[0] in (
        401,
        403,
    )
    assert request(setup.ports["production"], "/collections", setup.token("test"))[0] in (401, 403)


def test_token_signed_with_instance_key_and_has_expiry(setup: Setup) -> None:
    _issue_all(setup)
    claims = jwt_claims(setup.token("test"))
    assert claims["access"] == [{"collection": "test_memory_notes", "access": "rw"}]
    assert claims["exp"] > 0


def test_qdrant_check_is_ok_for_both_instances(setup: Setup) -> None:
    _issue_all(setup)
    results = check(REGISTRY, setup.root, ports=setup.ports)
    assert czy_zgodne(results), results
    assert [r.poziom for r in results] == ["ok"] * len(results)
    assert any("qdrant production" in r.komunikat for r in results)
    assert any("qdrant staging" in r.komunikat for r in results)


def test_check_detects_token_with_foreign_environment_collection(setup: Setup) -> None:
    _issue_all(setup)
    issue_token(
        REGISTRY, setup.root, "test", "memory", ["test_memory_notes"], port=setup.ports["staging"]
    )
    secret = znajdz(REGISTRY, "test", "memory", "qdrant-token")
    assert secret is not None
    forged = build_jwt(
        setup.keys["staging"], ["test_memory_notes", "staging_memory_notes"], 4102444800
    )
    secret.sciezka(setup.root).write_text(forged, encoding="utf-8")
    results = check(REGISTRY, setup.root, ["staging"], setup.ports)
    assert not czy_zgodne(results)
    assert any("poza prefiks test_memory_" in r.komunikat for r in results)


def test_check_detects_instance_without_key_requirement(tmp_path: Path) -> None:
    with qdrant_instance("staging", None) as port:
        results = check(REGISTRY, tmp_path, ["staging"], {"staging": port})
    assert not czy_zgodne(results)
    assert "oczekiwano 401" in results[0].komunikat


def test_check_reports_missing_instance(tmp_path: Path) -> None:
    results = check(REGISTRY, tmp_path, ["staging"], {"staging": free_port()})
    assert not czy_zgodne(results)
    assert "nie odpowiada" in results[0].komunikat


def test_check_command_returns_0_when_compliant(
    setup: Setup, capsys: pytest.CaptureFixture[str]
) -> None:
    _issue_all(setup)
    ports = [f"--port={name}={port}" for name, port in setup.ports.items()]
    assert qdrant.main(["--root", str(setup.root), "check", *ports]) == 0
    assert capsys.readouterr().out.endswith("OK\n")
    assert qdrant.main(["--root", str(setup.root), "check", "staging", *ports]) == 0
    assert qdrant.main(["--root", str(setup.root), "check", "staging", "--port=staging=1"]) == 1


def test_instance_skips_port_taken_by_another_listener(monkeypatch: pytest.MonkeyPatch) -> None:
    import socket

    import qdrant_helpers

    with socket.socket() as taken:
        taken.bind(("127.0.0.1", 0))
        taken.listen()
        busy = taken.getsockname()[1]
        ports = iter([busy])
        real = qdrant_helpers.free_port
        monkeypatch.setattr(qdrant_helpers, "free_port", lambda: next(ports, None) or real())
        with qdrant_instance("staging", None) as port:
            assert port != busy
            assert request(port, "/")[0] == 200
