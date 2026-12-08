# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           tools/release-pipeline/src/nexus_releases/repository/registry.py
# Responsibility:   Implements registry.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Rejestr repozytoriów Nexusa: `config/repositories.toml`."""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from ..errors import UsageError
from ..gate.config import LAYERS, PROFILES, binding_file, load_toml

KINDS = ("service", "web", "package", "client", "tool", "ecosystem")
ID_PATTERN = re.compile(r"^[a-z][a-z0-9]*(-[a-z0-9]+)*$")
#: Składniki będące częścią innej aplikacji wydają się razem z nią, ponieważ aplikację wydaje się jako całość (rozstrzygnięcie „Wydanie całej aplikacji”).
APPLICATION_PARTS = {
    **dict.fromkeys(("identity", "billing", "website"), "nexus-home"),
    **dict.fromkeys(
        ("agent", "memory", "workspace", "builder", "studio", "video", "audio", "agents"),
        "nexus-ai",
    ),
    "platform": "platforma",
}
REGISTRY_VARIABLE = "DANACO_NEXUS_2_RELEASES_REPOSITORIES"
DEFAULT_REGISTRY = binding_file(
    REGISTRY_VARIABLE,
    Path("tools") / "release-pipeline" / "config" / "repositories.toml",
    Path("data") / "repositories.toml",
)


@dataclass(frozen=True)
class RepositoryEntry:
    id: str
    repository: str
    layer: str
    kinds: tuple[str, ...]
    profiles: tuple[str, ...]

    @property
    def releasable(self) -> bool:
        """Deklaracja wydania aplikacji: składnik o nazwie aplikacji (rozstrzygnięcie „Wydanie całej
        aplikacji”)."""
        return self.repository == f"nexus-{self.id}"


def _strings(
    raw: dict[str, Any], field: str, allowed: tuple[str, ...], where: str
) -> tuple[str, ...]:
    values = raw.get(field)
    if not isinstance(values, list) or not values or not all(isinstance(v, str) for v in values):
        raise UsageError(f"{where}: `{field}` musi być niepustą listą napisów.")
    unknown = sorted(set(values) - set(allowed))
    if unknown:
        raise UsageError(f"{where}: nieznane wartości `{field}`: {', '.join(unknown)}.")
    return tuple(values)


def _entry(raw: dict[str, Any], position: int) -> RepositoryEntry:
    where = f"repositories.toml, wpis {position}"
    fields = ("id", "repository", "layer")
    missing = [f for f in fields if not isinstance(raw.get(f), str)]
    if missing:
        raise UsageError(f"{where}: brak pól {', '.join(missing)}.")
    identifier, layer = raw["id"], raw["layer"]
    if not ID_PATTERN.match(identifier):
        raise UsageError(f"{where}: id `{identifier}` nie jest nazwą małymi literami z myślnikami.")
    expected = APPLICATION_PARTS.get(identifier, f"nexus-{identifier}")
    if raw["repository"] != expected:
        raise UsageError(f"{where}: repozytorium `{raw['repository']}` powinno być `{expected}`.")
    if layer not in LAYERS:
        raise UsageError(f"{where}: `layer` spoza {', '.join(LAYERS)}.")
    profiles = _strings(raw, "profiles", PROFILES, where)
    if ("free" in profiles) != (layer != "premium"):
        raise UsageError(f"{where}: profil `free` wymagany wyłącznie dla layer różnego od premium.")
    return RepositoryEntry(
        identifier,
        raw["repository"],
        layer,
        _strings(raw, "kinds", KINDS, where),
        profiles,
    )


#: Repozytorium próbne jest tylko lokalne, poza rejestrem składników.
TRIAL = RepositoryEntry(
    "trial",
    "nexus-trial",
    "foundation",
    ("service",),
    ("python", "node", "shell", "free"),
)


def load_registry(
    path: Path = DEFAULT_REGISTRY, *, with_trial: bool = False
) -> dict[str, RepositoryEntry]:
    """Wczytuje i waliduje rejestr; kluczem jest id składnika, opcjonalnie z wpisem `trial`."""
    data = load_toml(path)
    if data.get("schema") != 1:
        raise UsageError(f"{path}: nieobsługiwana wartość `schema`.")
    entries: dict[str, RepositoryEntry] = {}
    for position, raw in enumerate(data.get("repository", []), start=1):
        entry = _entry(raw, position)
        if entry.id in entries:
            raise UsageError(f"{path}: powtórzone id `{entry.id}`.")
        entries[entry.id] = entry
    if not entries:
        raise UsageError(f"{path}: rejestr nie ma żadnego repozytorium.")
    return {**entries, TRIAL.id: TRIAL} if with_trial else entries

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
