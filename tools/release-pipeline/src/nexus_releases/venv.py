# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           tools/release-pipeline/src/nexus_releases/venv.py
# Responsibility:   Implements venv.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""`.venv` wersji z `requirements.lock` (z haszami) i kontrola jego zgodności z blokadą."""

from __future__ import annotations

import re
from pathlib import Path

from .artifact_files import REQUIREMENTS_FILE, TOOL_TIMEOUT_S
from .errors import ReleaseError
from .gate.locks import normalize_python_name
from .gate.run import run_command
from .version import PYTHON_ENVIRONMENT_DIRECTORY

PIN = re.compile(r"^(?P<name>[A-Za-z0-9][A-Za-z0-9._-]*)==(?P<version>[^\s;\\]+)")
DIST_INFO = re.compile(r"^(?P<name>.+)-(?P<version>[^-]+)\.dist-info$")


def _fail(program: str, code: int, output: str) -> ReleaseError:
    return ReleaseError(f"{program} (kod {code}): {output.strip()[-300:]}")


def locked_versions(requirements: Path) -> dict[str, str]:
    """Funkcja zwraca przypięte wersje (`nazwa==wersja`) z `requirements.lock`, z nazwami
    znormalizowanymi jak w `uv`."""
    pins: dict[str, str] = {}
    for line in requirements.read_text(encoding="utf-8").splitlines():
        match = PIN.match(line.strip())
        if match:
            pins[normalize_python_name(match["name"])] = match["version"]
    return pins


def installed_versions(venv: Path) -> dict[str, str]:
    installed: dict[str, str] = {}
    for site in venv.glob("lib/python*/site-packages"):
        for info in site.glob("*.dist-info"):
            match = DIST_INFO.match(info.name)
            if match:
                installed[normalize_python_name(match["name"])] = match["version"]
    return installed


def check_conformance(files: Path) -> None:
    """Zainstalowane pakiety `.venv` są dokładnie tymi z `requirements.lock`."""
    pins = locked_versions(files / REQUIREMENTS_FILE)
    installed = installed_versions(files / PYTHON_ENVIRONMENT_DIRECTORY)
    missing = sorted(pins.keys() - installed.keys())
    extra = sorted(installed.keys() - pins.keys())
    different = sorted(n for n in pins.keys() & installed.keys() if pins[n] != installed[n])
    if missing or extra or different:
        raise ReleaseError(
            f".venv niezgodny z {REQUIREMENTS_FILE}: brakuje {missing}, "
            f"nadmiarowe {extra}, inne wersje {different}."
        )


def build_venv(files: Path, python_version: str) -> None:
    """Funkcja uruchamia `uv venv --relocatable` i `uv pip install --require-hashes --no-deps` z
    listy wymagań."""
    requirements = files / REQUIREMENTS_FILE
    venv = files / PYTHON_ENVIRONMENT_DIRECTORY
    created = run_command(
        ["uv", "venv", "--relocatable", "--python", python_version, str(venv)],
        files,
        limit_s=TOOL_TIMEOUT_S,
    )
    if not created.ok:
        raise _fail("uv venv", created.code, created.output)
    installed = run_command(
        [
            "uv",
            "pip",
            "install",
            "--python",
            str(venv / "bin" / "python"),
            "--require-hashes",
            "--no-deps",
            "--requirement",
            str(requirements),
        ],
        files,
        limit_s=TOOL_TIMEOUT_S,
    )
    if not installed.ok:
        raise _fail("uv pip install", installed.code, installed.output)
    check_conformance(files)

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
