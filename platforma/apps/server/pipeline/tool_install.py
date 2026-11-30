# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
"""Instalacja `nexus-releases` i nakładki `danaco-nexus-releases-seal` na serwerze.

Narzędzie działa z osobnego środowiska `pipeline/tool/venv` zbudowanego z koła repozytorium, a nie
z drzewa roboczego, żeby konto potoku wykonywało kod, którego nie może zmienić. Nakładka roota jest
kopią samodzielnego pliku `seal.py` w `/usr/local/sbin`.
"""

from __future__ import annotations

import shutil
import subprocess
import tempfile
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

from services.files import zapisz_atomowo

from ..errors import BladInstalacji
from .registry_layout import PROJECT_ROOT

REPOSITORY = Path(__file__).resolve().parents[4] / "wydania"
TOOL_DIRECTORY = PROJECT_ROOT / "environments" / "pipeline" / "tool"
VENV_DIRECTORY = TOOL_DIRECTORY / "venv"
LAUNCHER = Path("/usr/local/bin/nexus-releases")
SEAL_OVERLAY = Path("/usr/local/sbin/danaco-nexus-releases-seal")
SEAL_SOURCE = Path(__file__).with_name("seal.py")
SEAL_SHEBANG = "#!/usr/bin/python3 -I\n"
PUBLIC_KEY_SOURCE = Path("/etc/danaco/secrets/danaco-nexus-2.0/pipeline/release-signing.pub")
PUBLIC_KEY_TARGET = (
    PROJECT_ROOT / "environments" / "pipeline" / "wydania" / "keys" / "release-signing.pub"
)
PYTHON_VERSION = "3.12"

Runner = Callable[[list[str], Path], None]


@dataclass(frozen=True)
class Paths:
    venv: Path = VENV_DIRECTORY
    launcher: Path = LAUNCHER
    overlay: Path = SEAL_OVERLAY
    public_key_source: Path = PUBLIC_KEY_SOURCE
    public_key_target: Path = PUBLIC_KEY_TARGET


def launcher_text(venv: Path) -> str:
    return f'#!/bin/sh\nexec {venv}/bin/nexus-releases "$@"\n'


def overlay_text() -> str:
    return SEAL_SHEBANG + SEAL_SOURCE.read_text(encoding="utf-8")


def _run(command: list[str], directory: Path) -> None:
    result = subprocess.run(  # noqa: S603
        command, cwd=directory, capture_output=True, text=True, check=False
    )
    if result.returncode != 0:
        raise BladInstalacji(f"{command[0]} (kod {result.returncode}): {result.stderr[-300:]}")


def build_venv(paths: Paths, run: Runner = _run) -> None:
    """Koło z repozytorium instalowane do czystego środowiska (stare środowisko jest zastępowane)."""
    if paths.venv.exists():
        shutil.rmtree(paths.venv)
    paths.venv.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=paths.venv.parent) as temporary:
        run(["uv", "build", "--wheel", "--out-dir", temporary, str(REPOSITORY)], REPOSITORY)
        wheel = next(Path(temporary).glob("nexus_platform-*.whl"), None)
        if wheel is None:
            raise BladInstalacji("uv build nie zostawił koła nexus_platform")
        run(["uv", "venv", "--python", PYTHON_VERSION, str(paths.venv)], paths.venv.parent)
        run(
            ["uv", "pip", "install", "--python", str(paths.venv / "bin" / "python"), str(wheel)],
            paths.venv.parent,
        )


def install(paths: Paths | None = None, run: Runner = _run) -> list[Path]:
    """Środowisko narzędzia, wywołanie `nexus-releases`, nakładka roota i klucz publiczny podpisu."""
    paths = paths or Paths()
    build_venv(paths, run)
    zapisz_atomowo(paths.launcher, launcher_text(paths.venv), 0o755)
    zapisz_atomowo(paths.overlay, overlay_text(), 0o755)
    paths.public_key_target.parent.mkdir(parents=True, exist_ok=True)
    zapisz_atomowo(
        paths.public_key_target, paths.public_key_source.read_text(encoding="utf-8"), 0o644
    )
    return [paths.launcher, paths.overlay, paths.public_key_target]
