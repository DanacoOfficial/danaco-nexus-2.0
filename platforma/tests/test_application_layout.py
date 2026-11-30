# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
"""Układ aplikacji (rozstrzygnięcia „Układ projektu i repozytoriów Nexus 2.0” oraz „Wydanie całej aplikacji”, przebudowa 10.10.2026): wersje, środowiska i punkty cofnięcia."""

from __future__ import annotations

import os
from pathlib import Path

import pytest

from server import environments_layout
from server.pipeline import registry_layout
from services import environment_link
from services.environments import ServicePaths, environment


@pytest.fixture
def paths(tmp_path: Path) -> ServicePaths:
    return ServicePaths(tmp_path, tmp_path / "environments" / "pipeline" / "wydania", tmp_path / "locks")


def test_part_runs_from_subdirectory_of_application_release(paths: ServicePaths) -> None:
    staging = environment("staging")
    assert paths.app_link(staging, "identity") == paths.environments / (
        "environments/staging/nexus-home/app"
    )
    assert paths.app_dir(staging, "identity") == paths.app_link(staging, "identity") / "konta"
    assert paths.data_dir(staging, "identity").parts[-3:] == ("nexus-home", "data", "identity")
    assert paths.release_versions("billing") == paths.environments / "releases" / "nexus-home"


def test_module_of_ai_shares_the_application_release(paths: ServicePaths) -> None:
    production = environment("production")
    assert paths.app_dir(production, "memory") == paths.app_link(production, "ai")
    assert paths.release_versions("studio") == paths.release_versions("ai")


def test_only_production_has_restore_points(paths: ServicePaths) -> None:
    assert paths.previous_dir(environment("staging"), "chat") is None
    assert paths.previous_dir(environment("production"), "chat") == (
        paths.environments / "releases" / "nexus-chat" / "rollback"
    )


def _release(paths: ServicePaths, version: str) -> None:
    (paths.release_files("chat", version)).mkdir(parents=True)


def test_first_production_version_becomes_the_base(paths: ServicePaths) -> None:
    production = environment("production")
    versions = [f"20261101-00000{n}-0000000{n}" for n in range(1, 4)]
    for version in versions:
        _release(paths, version)
        environment_link.switch_link(paths, production, "chat", version)
    restore = paths.previous_dir(production, "chat")
    assert (restore / "bazowy").resolve() == paths.release_files("chat", versions[0]).resolve()
    assert environment_link.previous_versions(paths, production, "chat") == [
        versions[1],
        versions[0],
    ]


def test_restore_points_keep_twenty_versions(paths: ServicePaths) -> None:
    production = environment("production")
    for n in range(23):
        version = f"20261101-0000{n:02d}-000000{n:02d}"
        _release(paths, version)
        environment_link.switch_link(paths, production, "chat", version)
    assert len(environment_link.previous_versions(paths, production, "chat")) == 20


def test_staging_switch_keeps_no_history(paths: ServicePaths) -> None:
    staging = environment("staging")
    for version in ("20261101-000001-00000001", "20261101-000002-00000002"):
        _release(paths, version)
        environment_link.switch_link(paths, staging, "chat", version)
    assert not (paths.environments / "releases" / "nexus-chat" / "rollback").exists()
    assert environment_link.current_version(paths, staging, "chat") == "20261101-000002-00000002"


def test_layout_has_application_directories_only() -> None:
    names = {
        d.path.split("/")[1]
        for d in environments_layout.DIRECTORIES
        if d.path.startswith("releases/")
    }
    assert len(names) == 16 and {"nexus-home", "nexus-ai", "nexus-desktop", "nexus-brand"} <= names
    assert not {"nexus-identity", "nexus-memory"} & names
    assert {
        d.path.replace("nexus-home", "<aplikacja>")
        for d in environments_layout.DIRECTORIES
        if "nexus-home" in d.path
    } == {
        "releases/<aplikacja>",
        "environments/staging/<aplikacja>",
        "environments/staging/<aplikacja>/config",
        "environments/staging/<aplikacja>/data",
        "environments/production/<aplikacja>",
        "environments/production/<aplikacja>/config",
        "environments/production/<aplikacja>/data",
        "releases/<aplikacja>/rollback",
    }


def test_release_store_points_at_application_versions(tmp_path: Path) -> None:
    created = registry_layout.link_versions(tmp_path)
    link = tmp_path / "environments" / "pipeline" / "wydania" / "apps" / "home" / "versions"
    assert str(link.relative_to(tmp_path)) in created
    assert link.resolve() == (tmp_path / "releases" / "nexus-home").resolve()
    assert registry_layout.link_versions(tmp_path) == []
    assert "identity" not in registry_layout.releasable_applications()
    assert {"desktop", "mobile", "brand"} <= set(registry_layout.releasable_applications())
    assert not os.path.isabs(os.readlink(link))


def test_application_links_are_relative(paths: ServicePaths) -> None:
    production = environment("production")
    _release(paths, "20261101-000001-00000001")
    environment_link.switch_link(paths, production, "chat", "20261101-000001-00000001")
    link = paths.app_link(production, "chat")
    assert os.readlink(link) == "../../../releases/nexus-chat/20261101-000001-00000001/files"
    base = paths.previous_dir(production, "chat") / "bazowy"
    assert os.readlink(base) == "../20261101-000001-00000001/files"
