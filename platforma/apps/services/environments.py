# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
"""Środowiska składników (production, test, staging) i ścieżki wydań oraz środowisk.

Układ projektu (rozstrzygnięcia „Układ projektu i repozytoriów Nexus 2.0” oraz „Wydanie całej aplikacji”,
przebudowa wnętrza 10.10.2026): wydaje się całą aplikację,
czyli element `nexus-<aplikacja>`: wersje w `releases/nexus-<aplikacja>/<wersja>`, środowisko
w `environments/{production,staging}/nexus-<aplikacja>/` (dowiązanie `app`, `config/`, `data/`),
punkty cofnięcia produkcji w `releases/nexus-<aplikacja>/rollback/1…20` i `bazowy`. Składnik będący
częścią aplikacji (pole `czesc` rejestru) działa z podkatalogu wydania i ma dane w `data/<id składnika>`.
"""

from __future__ import annotations

import os
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from .errors import BladSzablonu

PROJECT_ROOT = Path("/danaco-nexus/danaco-projects/danaco-nexus-2.0")
ENVIRONMENTS_DIR_VARIABLE = "NEXUS_ENVIRONMENTS_DIR"
RELEASES_DIR_VARIABLE = "NEXUS_RELEASES_DIR"
LOCKS_DIR_VARIABLE = "NEXUS_LOCKS_DIR"
PREVIOUS_LIMIT = 20
BASE_LINK = "bazowy"
#: katalog etapu w `environments/`
STAGE_DIRECTORY = {"production": "production", "staging": "staging", "test": "test"}
ENVIRONMENTS_SUBDIRECTORY = "environments"
RELEASES_SUBDIRECTORY = "releases"
ROLLBACK_DIRECTORY = "rollback"


class UnknownEnvironment(ValueError):
    """Identyfikator środowiska spoza production, test i staging."""


@dataclass(frozen=True)
class Environment:
    """Środowisko według konwencji środowisk; `registry_key` to jego klucz w `components.json`."""

    name: str
    registry_key: str
    unit_suffix: str


# Rejestr z kroku „Szkielet nexus-platform” ma jeszcze klucze `produkcja` i `przedsionek`; tabela znika
# razem z przemianowaniem rejestru według słownika.
ENVIRONMENTS = {
    "production": Environment("production", "produkcja", ""),
    "test": Environment("test", "test", "-test"),
    "staging": Environment("staging", "przedsionek", "-staging"),
}
ECOSYSTEM_ENVIRONMENTS = ("production", "test")


def environment(name: str) -> Environment:
    try:
        return ENVIRONMENTS[name]
    except KeyError:
        allowed = ", ".join(ENVIRONMENTS)
        raise UnknownEnvironment(f"nieznane środowisko {name!r}; dozwolone: {allowed}") from None


@dataclass(frozen=True)
class ServicePaths:
    """Miejsca na dysku: środowiska, rejestr wydań i blokady potoku."""

    environments: Path
    releases: Path
    locks: Path

    @classmethod
    def from_environment(cls, variables: Mapping[str, str] | None = None) -> ServicePaths:
        values = os.environ if variables is None else variables
        return cls(
            Path(values.get(ENVIRONMENTS_DIR_VARIABLE) or PROJECT_ROOT),
            Path(
                values.get(RELEASES_DIR_VARIABLE)
                or PROJECT_ROOT / "environments" / "pipeline" / "wydania"
            ),
            Path(values.get(LOCKS_DIR_VARIABLE) or PROJECT_ROOT / "environments" / "pipeline" / "locks"),
        )

    def component_dir(self, env: Environment, code_id: str) -> Path:
        """Katalog środowiska aplikacji (elementu), do której należy składnik."""
        return (
            self.environments
            / ENVIRONMENTS_SUBDIRECTORY
            / STAGE_DIRECTORY[env.name]
            / application_of(code_id)
        )

    def app_link(self, env: Environment, code_id: str) -> Path:
        return self.component_dir(env, code_id) / "app"

    def app_dir(self, env: Environment, code_id: str) -> Path:
        """Katalog, z którego działa składnik: wydanie aplikacji albo jego podkatalog części."""
        part = part_of(code_id)
        return self.app_link(env, code_id) / part if part else self.app_link(env, code_id)

    def data_dir(self, env: Environment, code_id: str) -> Path:
        return self.component_dir(env, code_id) / "data" / code_id

    def previous_dir(self, env: Environment, code_id: str) -> Path | None:
        """Punkty cofnięcia ma produkcja (`rollback/`); przedsionek przełącza się dowolnie."""
        if env.name != "production":
            return None
        return self.release_versions(code_id) / ROLLBACK_DIRECTORY

    def release_versions(self, code_id: str) -> Path:
        return self.environments / RELEASES_SUBDIRECTORY / application_of(code_id)

    def release_files(self, code_id: str, version: str) -> Path:
        return self.release_versions(code_id) / version / "files"

    def ecosystem_versions(self) -> Path:
        return self.releases / "ecosystem"

    def signing_key(self) -> Path:
        return self.releases / "keys" / "release-signing.pub"

    def events_log(self) -> Path:
        return self.releases / "log" / "events.jsonl"

    def switch_lock(self, env: Environment, code_id: str) -> Path:
        return self.locks / "switch" / f"{env.name}-{code_id}.lock"


def find_component(registry: list[dict[str, Any]], code_id: str) -> dict[str, Any]:
    """Wpis rejestru po identyfikatorze w kodzie (`identity`, `platform`…)."""
    for component in registry:
        if component["id_kodu"] == code_id:
            return component
    raise BladSzablonu(f"składnika {code_id!r} nie ma w rejestrze")


def target_name(env: Environment, code_id: str) -> str:
    return f"danaco-nexus-2-{code_id}{env.unit_suffix}.target"


def migrations_unit_name(env: Environment, code_id: str) -> str:
    return f"danaco-nexus-2-{code_id}-migrations{env.unit_suffix}.service"


def _registry_entries() -> dict[str, dict[str, Any]]:
    from .registry import wczytaj_rejestr

    return {entry["id_kodu"]: entry for entry in wczytaj_rejestr()}


def application_of(code_id: str) -> str:
    """Element (katalog aplikacji) składnika z pola `repozytorium` rejestru `components.json`."""
    entry = _registry_entries().get(code_id)
    return entry["repozytorium"] if entry else f"nexus-{code_id}"


def part_of(code_id: str) -> str | None:
    entry = _registry_entries().get(code_id)
    return entry.get("czesc") if entry else None


def application_id(code_id: str) -> str:
    """Identyfikator aplikacji, którą wydaje się razem ze składnikiem (`identity` → `home`)."""
    return application_of(code_id).removeprefix("nexus-")
