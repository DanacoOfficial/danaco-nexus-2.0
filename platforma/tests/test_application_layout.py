"""Układ aplikacji (rozstrzygnięcia 28 i 29): wersje, środowiska i punkty cofnięcia elementu."""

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
    return ServicePaths(tmp_path, tmp_path / "materialy" / "potok" / "wydania", tmp_path / "locks")


def test_part_runs_from_subdirectory_of_application_release(paths: ServicePaths) -> None:
    staging = environment("staging")
    assert paths.app_link(staging, "identity") == paths.environments / "nexus-home" / (
        "przedsionek/aplikacja"
    )
    assert paths.app_dir(staging, "identity") == paths.app_link(staging, "identity") / "konta"
    assert paths.data_dir(staging, "identity").parts[-3:] == ("przedsionek", "dane", "identity")
    assert paths.release_versions("billing") == paths.environments / "nexus-home" / "wersje"


def test_module_of_ai_shares_the_application_release(paths: ServicePaths) -> None:
    production = environment("production")
    assert paths.app_dir(production, "memory") == paths.app_link(production, "ai")
    assert paths.release_versions("studio") == paths.release_versions("ai")


def test_only_production_has_restore_points(paths: ServicePaths) -> None:
    assert paths.previous_dir(environment("staging"), "chat") is None
    assert paths.previous_dir(environment("production"), "chat") == (
        paths.environments / "nexus-chat" / "przywracanie"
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
    assert not (paths.environments / "nexus-chat" / "przywracanie").exists()
    assert environment_link.current_version(paths, staging, "chat") == "20261101-000002-00000002"


def test_layout_has_application_directories_only() -> None:
    names = {d.path.split("/", 1)[0] for d in environments_layout.DIRECTORIES}
    assert len(names) == 16 and {"nexus-home", "nexus-ai", "nexus-desktop", "nexus-brand"} <= names
    assert not {"nexus-identity", "nexus-memory", "environments"} & names
    assert {d.path.split("/", 1)[1] for d in environments_layout.DIRECTORIES} == {
        "wersje",
        "przedsionek",
        "przedsionek/konfiguracja",
        "przedsionek/dane",
        "produkcja",
        "produkcja/konfiguracja",
        "produkcja/dane",
        "przywracanie",
    }


def test_release_store_points_at_application_versions(tmp_path: Path) -> None:
    created = registry_layout.link_versions(tmp_path)
    link = tmp_path / "materialy" / "potok" / "wydania" / "apps" / "home" / "versions"
    assert str(link.relative_to(tmp_path)) in created
    assert link.resolve() == (tmp_path / "nexus-home" / "wersje").resolve()
    assert registry_layout.link_versions(tmp_path) == []
    assert "identity" not in registry_layout.releasable_applications()
    assert {"desktop", "mobile", "brand"} <= set(registry_layout.releasable_applications())
    assert not os.path.isabs(os.readlink(link))


def test_application_links_are_relative(paths: ServicePaths) -> None:
    production = environment("production")
    _release(paths, "20261101-000001-00000001")
    environment_link.switch_link(paths, production, "chat", "20261101-000001-00000001")
    link = paths.app_link(production, "chat")
    assert os.readlink(link) == "../wersje/20261101-000001-00000001/files"
    base = paths.previous_dir(production, "chat") / "bazowy"
    assert os.readlink(base) == "../wersje/20261101-000001-00000001/files"
