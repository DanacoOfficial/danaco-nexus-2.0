# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
"""`nexus-platform services migrate`: start jednostki migracji składnika rolą `_migrator`.

Wersja jest wersją aplikacji (rozstrzygnięcie „Wydanie całej aplikacji”); część aplikacji migruje z podkatalogu wydania.
"""

from __future__ import annotations

from pathlib import Path

from nexus_releases.errors import BladWydania
from nexus_releases.lock import Blokada

from .component_units import render_component_units
from .environments import application_id, migrations_unit_name, part_of
from .errors import SwitchError, SwitchUsageError
from .install import Deployment, platform_command, resolve
from .release_check import verify_release
from .source_check import verify_source

PHASES = ("expand", "data", "contract")


def drop_in_text(version: str, phase: str, files: Path) -> str:
    """Wersja i faza dla jednostki oraz katalog wydania zamiast dowiązania `app`."""
    return (
        "[Service]\n"
        f"WorkingDirectory={files}\n"
        f"Environment=NEXUS_VERSION={version}\n"
        f"Environment=NEXUS_MIGRATION_PHASE={phase}\n"
    )


def migrate(
    code_id: str,
    env_name: str,
    version: str,
    phase: str,
    deployment: Deployment,
    lock: Path | None = None,
) -> str:
    """Wykonuje migracje wersji w danej fazie i zwraca nazwę uruchomionej jednostki."""
    if phase not in PHASES:
        raise SwitchUsageError(f"nieznana faza {phase!r}; dozwolone: {', '.join(PHASES)}")
    env, component = resolve(env_name, code_id, deployment)
    paths = deployment.paths
    unit = migrations_unit_name(env, code_id)
    application = application_id(code_id)
    part = part_of(code_id)
    try:
        with Blokada(paths.switch_lock(env, application)):
            files = verify_release(
                paths, application, version, deployment.run, deployment.trusted_uid
            )
            verify_source(
                paths, env, application, version, lock, deployment.run, deployment.trusted_uid
            )
            if part:
                files = files / part
            rendered = render_component_units(
                component, env, paths, platform_command=platform_command()
            )
            if unit not in rendered:
                raise SwitchError(f"składnik {code_id} nie ma bazy ani jednostki migracji")
            systemd = deployment.units()
            systemd.install({unit: rendered[unit]})
            with systemd.drop_in(unit, drop_in_text(version, phase, files)):
                systemd.start_and_wait(unit)
    except SwitchError:
        raise
    except BladWydania as error:
        raise SwitchError(str(error)) from error
    return unit
