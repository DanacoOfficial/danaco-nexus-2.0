# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
"""Jednostki systemd składnika w środowisku: render z szablonów, instalacja i sterowanie systemd."""

from __future__ import annotations

import shutil
from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from server.database_clusters import environment_cluster

from . import units
from .environments import (
    Environment,
    ServicePaths,
    migrations_unit_name,
    target_name,
)
from .errors import SwitchError
from .files import czytaj, zapisz_atomowo
from .registry import limity_przedsionkow
from .release_check import Runner, run_command

COMPONENT_TEMPLATES = units.SZABLONY / "components"
TARGET_TEMPLATE = "app.target.template"
MIGRATIONS_TEMPLATE = "app-migrations.service.template"
SYSTEMD_DIR = Path("/etc/systemd/system")
RUNTIME_DIR = Path("/run/systemd/system")
DROP_IN_NAME = "90-run.conf"
PLATFORM_COMMAND = "/usr/local/bin/nexus-platform"
MIGRATIONS_ROLE = "migracje"
SYSTEMCTL_FALLBACK = "/usr/bin/systemctl"
VALUES_SOURCE = "components.json"


def _migrations_unit(component: dict[str, Any], env: Environment) -> dict[str, Any] | None:
    for unit in component["jednostki"]:
        if unit.get("rola") == MIGRATIONS_ROLE and env.registry_key in unit["srodowiska"]:
            return unit
    return None


def unit_values(
    component: dict[str, Any],
    env: Environment,
    paths: ServicePaths,
    platform_command: str = PLATFORM_COMMAND,
) -> dict[str, str]:
    """Wartości symboli szablonów jednostek składnika w środowisku."""
    code_id = component["id_kodu"]
    settings = component["srodowiska"].get(env.registry_key, {})
    cluster = environment_cluster(env.registry_key)
    values = {
        "COMPONENT": code_id,
        "ENVIRONMENT": env.name,
        "ACCOUNT": settings.get("konto", ""),
        "DATABASE": settings.get("baza", ""),
        "MIGRATOR_ROLE": settings.get("rola_migrator", ""),
        "ENVIRONMENT_DIR": str(paths.component_dir(env, code_id)),
        "RELEASES_DIR": str(paths.releases),
        "APP_DIR": str(paths.app_dir(env, code_id)),
        "DATA_DIR": str(paths.data_dir(env, code_id)),
        "PG_SOCKET_DIR": cluster.socket_dir,
        "PG_PORT": str(cluster.port),
        "POSTGRES_UNIT": f"{cluster.unit}.service",
        "PLATFORM_COMMAND": platform_command,
    }
    unit = _migrations_unit(component, env)
    if unit is not None:
        limits = limity_przedsionkow(unit["limity"]) if env.name == "staging" else unit["limity"]
        values |= {
            "ON_FAILURE": str(unit["on_failure"]),
            "MEMORY_HIGH": str(limits["MemoryHigh"]),
            "MEMORY_MAX": str(limits["MemoryMax"]),
            "TASKS_MAX": str(limits["TasksMax"]),
            "CPU_WEIGHT": str(limits["CPUWeight"]),
            "MEMORY_SWAP_MAX": str(limits["MemorySwapMax"]),
        }
    return values


def render_component_units(
    component: dict[str, Any],
    env: Environment,
    paths: ServicePaths,
    templates: Path = COMPONENT_TEMPLATES,
    platform_command: str = PLATFORM_COMMAND,
) -> dict[str, str]:
    """Nazwa jednostki -> treść; jednostka migracji tylko dla składnika z bazą i jednostką migracji."""
    values = unit_values(component, env, paths, platform_command)
    code_id = component["id_kodu"]
    rendered: dict[str, str] = {}
    if values["DATABASE"] and "MEMORY_MAX" in values:
        rendered[migrations_unit_name(env, code_id)] = _render(
            templates / MIGRATIONS_TEMPLATE, values
        )
    rendered[target_name(env, code_id)] = _render(templates / TARGET_TEMPLATE, values)
    return rendered


def _render(template: Path, values: dict[str, str]) -> str:
    text = units.renderuj(czytaj(template), values, template.name)
    return units.naglowek(f"components/{template.name}", VALUES_SOURCE) + text


@dataclass
class Systemd:
    """Katalog jednostek i polecenia `systemctl`; `run` podmieniany w testach."""

    directory: Path = SYSTEMD_DIR
    run: Runner = run_command
    runtime_directory: Path = RUNTIME_DIR

    def _systemctl(self, *arguments: str) -> None:
        program = shutil.which("systemctl") or SYSTEMCTL_FALLBACK
        result = self.run([program, *arguments])
        if result.returncode != 0:
            detail = (result.stderr or result.stdout or "").strip().splitlines()
            raise SwitchError(
                f"systemctl {' '.join(arguments)}: {detail[-1] if detail else 'błąd'}"
            )

    def install(self, rendered: dict[str, str]) -> list[str]:
        """Zapisuje zmienione jednostki (0644) i zwraca ich nazwy."""
        changed = []
        for name, text in rendered.items():
            path = self.directory / name
            if path.is_file() and czytaj(path) == text:
                continue
            zapisz_atomowo(path, text, 0o644)
            changed.append(name)
        return changed

    def daemon_reload(self) -> None:
        self._systemctl("daemon-reload")

    def restart(self, unit: str) -> None:
        self._systemctl("restart", unit)

    def start_and_wait(self, unit: str) -> None:
        self._systemctl("start", "--wait", unit)

    @contextmanager
    def drop_in(self, unit: str, text: str) -> Iterator[None]:
        """Tymczasowe ustawienia jednostki w `/run`; znikają po uruchomieniu, także przy błędzie."""
        folder = self.runtime_directory / f"{unit}.d"
        path = folder / DROP_IN_NAME
        zapisz_atomowo(path, text, 0o644)
        try:
            self.daemon_reload()
            yield
        finally:
            path.unlink(missing_ok=True)
            self.daemon_reload()
