# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/ai-media-core/src/nexus_media/frames/chrome.py
# Responsibility:   Implements chrome.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Przypięta wersja chrome i lokalizacja programów potrzebnych do renderu."""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
from functools import cache
from importlib import resources
from pathlib import Path

from .errors import ChromeVersionMismatch, RenderEnvironmentError

CHROME_ENV = "DANACO_NEXUS_2_CHROME_PATH"
NODE_ENV = "DANACO_NEXUS_2_NODE_PATH"
PLAYWRIGHT_MODULES_ENV = "DANACO_NEXUS_2_PLAYWRIGHT_MODULES"
VERSION_PATTERN = re.compile(r"(\d+\.\d+\.\d+\.\d+)")


@cache
def pinned_chrome_version() -> str:
    """Funkcja zwraca wersję chrome zapisaną w artefakcie wydania (plik chrome-version.json)."""
    text = resources.files("nexus_media.frames").joinpath("chrome-version.json").read_text("utf-8")
    return str(json.loads(text)["version"])


def find_program(env_name: str, default_name: str) -> str:
    """Funkcja zwraca ścieżkę programu: ze zmiennej środowiska albo przez wyszukanie w PATH."""
    configured = os.environ.get(env_name)
    found = configured if configured else shutil.which(default_name)
    if not found or not Path(found).is_file():
        raise RenderEnvironmentError(
            f"Nie znaleziono programu {default_name}; ustaw {env_name} albo dodaj go do PATH."
        )
    return found


def find_playwright_modules(node: str) -> str:
    """Funkcja zwraca katalog node_modules z Playwright: ze zmiennej środowiska albo globalny
    katalog npm obok node."""
    configured = os.environ.get(PLAYWRIGHT_MODULES_ENV)
    if configured:
        return configured
    npm = Path(node).with_name("npm")
    if not npm.is_file():
        raise RenderEnvironmentError(f"Brak npm obok {node}; ustaw {PLAYWRIGHT_MODULES_ENV}.")
    result = subprocess.run([npm, "root", "-g"], capture_output=True, text=True, check=False)
    modules = result.stdout.strip()
    if result.returncode != 0 or not (Path(modules) / "playwright").is_dir():
        raise RenderEnvironmentError(
            f"Nie znaleziono pakietu playwright; ustaw {PLAYWRIGHT_MODULES_ENV}."
        )
    return modules


def installed_chrome_version(chrome: str) -> str:
    """Funkcja zwraca wersję zainstalowanego chrome odczytaną z `chrome --version`."""
    result = subprocess.run([chrome, "--version"], capture_output=True, text=True, check=False)
    match = VERSION_PATTERN.search(result.stdout)
    if result.returncode != 0 or match is None:
        raise RenderEnvironmentError(f"Nie udało się odczytać wersji chrome z {chrome}.")
    return match.group(1)


def verify_chrome(chrome: str) -> str:
    """Zwraca wersję chrome po sprawdzeniu zgodności z przypiętą."""
    installed = installed_chrome_version(chrome)
    pinned = pinned_chrome_version()
    if installed != pinned:
        raise ChromeVersionMismatch(
            f"Zainstalowany chrome {installed} różni się od przypiętego {pinned}."
        )
    return installed

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
