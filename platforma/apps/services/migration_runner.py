# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
"""`nexus-platform services run-migration`: polecenie `[migrations] command` z `nexus-release.toml`.

Wywołuje je jednostka migracji z katalogu wydania, z połączeniem rolą `_migrator` zapisanym
w zmiennych `PG*` jednostki. Polecenie nie przechodzi przez powłokę.
"""

from __future__ import annotations

import shlex
import subprocess
import tomllib
from pathlib import Path

from .errors import SwitchError

RELEASE_FILE = "nexus-release.toml"


def migration_command(release_dir: Path) -> list[str]:
    """Polecenie migracji z manifestu wydania: napis (dzielony jak w powłoce) albo lista."""
    path = release_dir / RELEASE_FILE
    try:
        with path.open("rb") as handle:
            command = tomllib.load(handle)["migrations"]["command"]
    except (OSError, KeyError, tomllib.TOMLDecodeError) as error:
        raise SwitchError(f"{path}: brak sekcji [migrations] z polem command") from error
    arguments = shlex.split(command) if isinstance(command, str) else command
    if not arguments or not all(isinstance(argument, str) for argument in arguments):
        raise SwitchError(f"{path}: [migrations] command jest pusty albo niepoprawny")
    return list(arguments)


def run_migration(release_dir: Path) -> int:
    """Kod wyjścia polecenia migracji; błąd manifestu to `SwitchError`."""
    try:
        return subprocess.run(  # noqa: S603
            migration_command(release_dir), cwd=release_dir, check=False
        ).returncode
    except OSError as error:
        raise SwitchError(f"polecenie migracji nie do uruchomienia ({error})") from error
