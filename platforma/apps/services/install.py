# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
"""`nexus-platform services switch`: jedyne przestawienie dowiązania `app` środowiska składnika.

Kolejność: kontrola wydania i źródła wersji (zamek albo kanał staging), render jednostek,
przestawienie dowiązania jednym `rename(2)`, instalacja jednostek, `daemon-reload`, restart
celu składnika i `nexus-doctor`. Przy błędzie kontroli dowiązanie zostaje bez zmian; cofnięcie
po nieudanym `nexus-doctor` zleca potok tym samym poleceniem z wersją poprzednią.
"""

from __future__ import annotations

import json
import os
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from nexus_releases.errors import BladWydania
from nexus_releases.lock import Blokada

from . import environment_link
from .component_units import PLATFORM_COMMAND, Systemd, render_component_units
from .environments import (
    ECOSYSTEM_ENVIRONMENTS,
    Environment,
    ServicePaths,
    UnknownEnvironment,
    environment,
    find_component,
    target_name,
)
from .errors import BladSzablonu, SwitchError, SwitchUsageError
from .registry import wczytaj_rejestr
from .release_check import Runner, run_command, verify_release
from .source_check import verify_source

PLATFORM_COMMAND_VARIABLE = "NEXUS_PLATFORM_COMMAND"
DOCTOR_COMMAND_VARIABLE = "NEXUS_DOCTOR_COMMAND"
DOCTOR_COMMAND = "nexus-doctor"
Report = Callable[[str], None]


def platform_command() -> str:
    return os.environ.get(PLATFORM_COMMAND_VARIABLE) or PLATFORM_COMMAND


@dataclass
class Deployment:
    """Zależności przestawienia; testy podmieniają `run`, `systemd` i zaufane UID."""

    paths: ServicePaths = field(default_factory=ServicePaths.from_environment)
    registry: list[dict[str, Any]] = field(default_factory=wczytaj_rejestr)
    run: Runner = run_command
    systemd: Systemd | None = None
    trusted_uid: int = 0
    report: Report = print

    def units(self) -> Systemd:
        return self.systemd or Systemd(run=self.run)


@dataclass(frozen=True)
class SwitchResult:
    component: str
    environment: str
    version: str
    previous: str | None
    installed_units: tuple[str, ...]


def resolve(env_name: str, code_id: str, deployment: Deployment) -> tuple[Environment, dict]:
    try:
        env = environment(env_name)
        return env, find_component(deployment.registry, code_id)
    except (UnknownEnvironment, BladSzablonu) as error:
        raise SwitchUsageError(str(error)) from error


def run_doctor(env: Environment, code_id: str, deployment: Deployment) -> None:
    command = os.environ.get(DOCTOR_COMMAND_VARIABLE) or DOCTOR_COMMAND
    try:
        result = deployment.run([command, "--environment", env.name, "--component", code_id])
    except OSError as error:
        raise SwitchError(f"nexus-doctor nie do uruchomienia ({error})") from error
    if result.returncode != 0:
        raise SwitchError(f"nexus-doctor: kontrola składnika {code_id} w {env.name} czerwona")


def application_components(application: str, deployment: Deployment) -> list[dict]:
    """Składniki aplikacji (rozstrzygnięcie „Wydanie całej aplikacji”): przełącza się całą aplikację, nie jej część."""
    _, entry = resolve("production", application, deployment)
    element = entry["repozytorium"]
    if element != f"nexus-{application}":
        raise SwitchUsageError(
            f"{application} jest częścią aplikacji {element}; przełącza się całą aplikację "
            f"({element.removeprefix('nexus-')})"
        )
    return [c for c in deployment.registry if c["repozytorium"] == element]


def switch(
    code_id: str,
    env_name: str,
    version: str,
    deployment: Deployment,
    lock: Path | None = None,
) -> SwitchResult:
    """Przestawia aplikację `code_id` na wersję z rejestru wydań; zwraca opis wykonanych zmian.

    Jedno dowiązanie `aplikacja` obejmuje wszystkie składniki aplikacji: jednostki każdego
    składnika są renderowane i restartowane po przestawieniu, a kontrola obejmuje każdy z nich.
    """
    env, _ = resolve(env_name, code_id, deployment)
    components = application_components(code_id, deployment)
    paths = deployment.paths
    try:
        with Blokada(paths.switch_lock(env, code_id)):
            verify_release(paths, code_id, version, deployment.run, deployment.trusted_uid)
            verify_source(
                paths, env, code_id, version, lock, deployment.run, deployment.trusted_uid
            )
            rendered = {}
            for component in components:
                rendered |= render_component_units(
                    component, env, paths, platform_command=platform_command()
                )
            previous = environment_link.switch_link(paths, env, code_id, version)
            systemd = deployment.units()
            installed = systemd.install(rendered)
            systemd.daemon_reload()
            for component in components:
                systemd.restart(target_name(env, component["id_kodu"]))
            for component in components:
                run_doctor(env, component["id_kodu"], deployment)
    except SwitchError:
        raise
    except BladWydania as error:
        raise SwitchError(str(error)) from error
    return SwitchResult(code_id, env.name, version, previous, tuple(installed))


def read_lock_versions(lock: Path) -> list[tuple[str, str]]:
    """Pary (składnik, wersja) z zamka w kolejności `start_order`, potem nazwy."""
    try:
        components = json.loads(lock.read_text(encoding="utf-8"))["components"]
        ordered = sorted(
            components.items(), key=lambda item: (item[1].get("start_order", 0), item[0])
        )
        return [(code_id, entry["version"]) for code_id, entry in ordered]
    except (OSError, KeyError, TypeError, AttributeError, json.JSONDecodeError) as error:
        raise SwitchError(f"{lock}: zamek bez poprawnej sekcji components") from error


def switch_ecosystem(
    env_name: str, lock: Path | None, deployment: Deployment
) -> list[SwitchResult]:
    """Przestawia wszystkie składniki z zamka; pierwszy błąd przerywa i wymienia już przestawione."""
    if env_name not in ECOSYSTEM_ENVIRONMENTS:
        raise SwitchUsageError(
            f"ekosystem przestawia środowiska {', '.join(ECOSYSTEM_ENVIRONMENTS)}, nie {env_name!r}"
        )
    if lock is None:
        raise SwitchError("przestawienie ekosystemu wymaga zamka (--lock)")
    results: list[SwitchResult] = []
    for code_id, version in read_lock_versions(lock):
        try:
            results.append(switch(code_id, env_name, version, deployment, lock))
        except SwitchError as error:
            done = ", ".join(result.component for result in results) or "żaden"
            raise type(error)(f"{code_id}: {error} (przestawione wcześniej: {done})") from error
        deployment.report(f"{code_id}: {version}")
    return results


def deploy_caddy(env_name: str, deployment: Deployment) -> None:
    """Wdrożenie serwera Caddy środowiska poleceniem `caddy deploy` (render i przeładowanie)."""
    result = deployment.run([platform_command(), "caddy", "deploy", "--environment", env_name])
    if result.returncode != 0:
        raise SwitchError(f"caddy deploy dla {env_name} zakończone błędem")
