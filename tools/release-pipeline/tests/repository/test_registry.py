# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           tools/release-pipeline/tests/repository/test_registry.py
# Responsibility:   Implements test_registry.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Rejestr repozytoriów: 28 wpisów zgodnych z rejestrem składników i walidacja błędów."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from nexus_releases.errors import UsageError
from nexus_releases.repository.registry import DEFAULT_REGISTRY, load_registry

COMPONENTS = (
    Path(__file__).resolve().parents[4] / "services" / "platform-server" / "src" / "platform_server" / "components.json"
)
LAYER_OF_TIER = {1: "foundation", 2: "free", 3: "premium", 4: "foundation"}

VALID = """\
schema = 1
[[repository]]
id = "alpha"
repository = "nexus-alpha"
layer = "free"
kinds = ["service"]
profiles = ["python", "free"]
"""


def _write(tmp_path: Path, text: str) -> Path:
    path = tmp_path / "repositories.toml"
    path.write_text(text, encoding="utf-8")
    return path


def test_registry_has_components_and_applications_without_services() -> None:
    registry = load_registry()
    components = [
        c for c in json.loads(COMPONENTS.read_text(encoding="utf-8")) if c["id"] != "migracja"
    ]
    without_services = {"desktop", "mobile", "brand"}
    assert len(registry) == 28
    assert {e.id: e.repository for e in registry.values() if e.id not in without_services} == {
        c["id_kodu"]: c["repozytorium"] for c in components
    }
    assert {c["id_kodu"]: c.get("czesc") for c in components if c.get("czesc")} == {
        "home": "panel-konta",
        "identity": "konta",
        "billing": "plany-i-platnosci",
        "website": "strona",
    }
    assert {c["id_kodu"]: LAYER_OF_TIER[c["warstwa"]] for c in components} == {
        e.id: e.layer for e in registry.values() if e.id not in without_services
    }


def test_free_profile_split_is_19_and_9() -> None:
    entries = load_registry().values()
    assert sum("free" in e.profiles for e in entries) == 19
    assert sum(e.layer == "premium" for e in entries) == 9


def test_default_registry_is_the_repository_file() -> None:
    assert DEFAULT_REGISTRY.name == "repositories.toml"
    assert DEFAULT_REGISTRY.parent.name == "config"


def test_valid_entry_loads(tmp_path: Path) -> None:
    entry = load_registry(_write(tmp_path, VALID))["alpha"]
    assert (entry.layer, entry.kinds, entry.profiles) == ("free", ("service",), ("python", "free"))


@pytest.mark.parametrize(
    ("old", "new", "message"),
    [
        ('"nexus-alpha"', '"nexus-beta"', "powinno być `nexus-alpha`"),
        ('"free"\nkinds', '"nowa"\nkinds', "`layer` spoza"),
        ('["service"]', '["backend"]', "nieznane wartości `kinds`"),
        ('["python", "free"]', '["python"]', "profil `free` wymagany"),
        ('["python", "free"]', '["python", "free", "ruby"]', "nieznane wartości `profiles`"),
        ('id = "alpha"', 'id = "Alpha"', "nie jest nazwą małymi literami"),
        ('layer = "free"', "", "brak pól layer"),
        ("schema = 1", "schema = 2", "nieobsługiwana wartość `schema`"),
        ('kinds = ["service"]', "kinds = []", "niepustą listą"),
    ],
)
def test_invalid_entry_is_rejected(tmp_path: Path, old: str, new: str, message: str) -> None:
    with pytest.raises(UsageError, match=message):
        load_registry(_write(tmp_path, VALID.replace(old, new)))


def test_part_belongs_to_its_application(tmp_path: Path) -> None:
    identity = VALID.replace('"alpha"', '"identity"')
    entry = load_registry(_write(tmp_path, identity.replace('"nexus-alpha"', '"nexus-home"')))
    assert not entry["identity"].releasable
    with pytest.raises(UsageError, match="powinno być `nexus-home`"):
        load_registry(_write(tmp_path, identity.replace('"nexus-alpha"', '"nexus-identity"')))


def test_application_entry_is_releasable() -> None:
    registry = load_registry()
    assert {e.id for e in registry.values() if e.releasable} == {
        "home",
        "ai",
        "one",
        "mail",
        "chat",
        "cloud",
        "calendar",
        "contacts",
        "photos",
        "search",
        "password",
        "wallet",
        "design",
        "desktop",
        "mobile",
        "brand",
    }


def test_duplicate_id_and_empty_registry_are_rejected(tmp_path: Path) -> None:
    with pytest.raises(UsageError, match="powtórzone id"):
        load_registry(_write(tmp_path, VALID + VALID.replace("schema = 1\n", "")))
    with pytest.raises(UsageError, match="nie ma żadnego repozytorium"):
        load_registry(_write(tmp_path, "schema = 1\n"))

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
