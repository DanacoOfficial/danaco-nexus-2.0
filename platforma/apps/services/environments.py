"""Środowiska składników (production, test, staging) i ścieżki rejestru wydań oraz środowisk."""

from __future__ import annotations

import os
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from .errors import BladSzablonu

PROJECT_ROOT = Path("/danaco-projects/danaco-nexus-2.0")
ENVIRONMENTS_DIR_VARIABLE = "NEXUS_ENVIRONMENTS_DIR"
RELEASES_DIR_VARIABLE = "NEXUS_RELEASES_DIR"
LOCKS_DIR_VARIABLE = "NEXUS_LOCKS_DIR"
PREVIOUS_LIMIT = 5


class UnknownEnvironment(ValueError):
    """Identyfikator środowiska spoza production, test i staging."""


@dataclass(frozen=True)
class Environment:
    """Środowisko według konwencji 5.1.1; `registry_key` to jego klucz w `components.json`."""

    name: str
    registry_key: str
    unit_suffix: str


# Rejestr z kroku platforma.E10 ma jeszcze klucze `produkcja` i `przedsionek`; tabela znika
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
            Path(values.get(ENVIRONMENTS_DIR_VARIABLE) or PROJECT_ROOT / "environments"),
            Path(
                values.get(RELEASES_DIR_VARIABLE)
                or PROJECT_ROOT / "materialy" / "potok" / "wydania"
            ),
            Path(values.get(LOCKS_DIR_VARIABLE) or PROJECT_ROOT / "materialy" / "potok" / "locks"),
        )

    def component_dir(self, env: Environment, code_id: str) -> Path:
        return self.environments / env.name / code_id

    def app_link(self, env: Environment, code_id: str) -> Path:
        return self.component_dir(env, code_id) / "app"

    def previous_dir(self, env: Environment, code_id: str) -> Path:
        return self.component_dir(env, code_id) / "previous"

    def release_versions(self, code_id: str) -> Path:
        return self.releases / "apps" / code_id / "versions"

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
    return f"danaco-nexus-{code_id}{env.unit_suffix}.target"


def migrations_unit_name(env: Environment, code_id: str) -> str:
    return f"danaco-nexus-{code_id}-migrations{env.unit_suffix}.service"
