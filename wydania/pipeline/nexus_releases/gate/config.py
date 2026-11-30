# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
"""Wczytywanie `nexus-release.toml` repozytorium oraz plików wiążących platformy."""

from __future__ import annotations

import hashlib
import json
import tomllib
from pathlib import Path
from typing import Any

from ..errors import BladUzycia

PROFILES = ("python", "node", "go", "rust", "shell", "web", "free", "package")
LAYERS = ("foundation", "free", "premium")
TOOL_VERSIONS_IN_REPOSITORY = Path("config") / "tool-versions.toml"
TOOL_VERSIONS_IN_PACKAGE = Path("data") / "tool-versions.toml"
FREE_LIST_IN_REPOSITORY = Path("..") / "umowy" / "contracts" / "free-without-ai.json"
FREE_LIST_IN_PACKAGE = Path("data") / "contracts" / "free-without-ai.json"


def _in_repository() -> Path | None:
    """Katalog `wydania` repozytorium, gdy kod działa z drzewa repozytorium."""
    root = Path(__file__).resolve().parents[3]
    return root if (root / TOOL_VERSIONS_IN_REPOSITORY).is_file() else None


def binding_file(in_repository: Path, in_package: Path) -> Path:
    """Plik wiążący platformy z repozytorium albo, w zainstalowanym pakiecie, z katalogu `data`."""
    root = _in_repository()
    if root is not None:
        return root / in_repository
    return Path(__file__).resolve().parents[1] / in_package


DEFAULT_TOOL_VERSIONS = binding_file(TOOL_VERSIONS_IN_REPOSITORY, TOOL_VERSIONS_IN_PACKAGE)
DEFAULT_FREE_LIST = binding_file(FREE_LIST_IN_REPOSITORY, FREE_LIST_IN_PACKAGE)


def load_toml(path: Path) -> dict[str, Any]:
    try:
        return tomllib.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        raise BladUzycia(f"Brak pliku {path}.") from None
    except tomllib.TOMLDecodeError as error:
        raise BladUzycia(f"Plik {path} nie jest poprawnym TOML: {error}") from error


def load_release(directory: Path) -> dict[str, Any]:
    release = load_toml(directory / "nexus-release.toml")
    for field in ("id", "layer", "profiles"):
        if field not in release:
            raise BladUzycia(f"nexus-release.toml: brak pola `{field}`.")
    if release["layer"] not in LAYERS:
        raise BladUzycia(f"nexus-release.toml: `layer` spoza {', '.join(LAYERS)}.")
    unknown = sorted(set(release["profiles"]) - set(PROFILES))
    if unknown:
        raise BladUzycia(f"nexus-release.toml: nieznane profile: {', '.join(unknown)}.")
    return release


def select_profiles(release: dict[str, Any], requested: list[str] | None) -> frozenset[str]:
    """Profile z wiersza poleceń muszą być podzbiorem profili zadeklarowanych w repozytorium."""
    declared = set(release["profiles"])
    if not requested:
        return frozenset(declared)
    foreign = sorted(set(requested) - declared)
    if foreign:
        raise BladUzycia(f"Profile spoza nexus-release.toml: {', '.join(foreign)}.")
    return frozenset(requested)


def load_tool_versions(path: Path) -> dict[str, Any]:
    data = load_toml(path)
    if data.get("schema") != 1:
        raise BladUzycia(f"{path}: nieobsługiwana wartość `schema`.")
    return data


def load_free_list(path: Path) -> tuple[dict[str, Any], str]:
    """Zwraca listę i jej sumę SHA-256 (wersja listy przypięta w raporcie kontroli jakości)."""
    try:
        raw = path.read_bytes()
    except FileNotFoundError:
        raise BladUzycia(f"Brak pliku listy Free bez AI: {path}.") from None
    return json.loads(raw), hashlib.sha256(raw).hexdigest()
