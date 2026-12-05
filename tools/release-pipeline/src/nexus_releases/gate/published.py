# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           tools/release-pipeline/src/nexus_releases/gate/published.py
# Responsibility:   Implements published.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Wykaz pakietów wydanych `registries/published.jsonl` (platform.md, rozdział „Pakiety npm i Python
(rodzaj artefaktu `package`)”)."""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

from .locks import normalize_python_name


@dataclass(frozen=True)
class PublishedRow:
    ecosystem: str
    name: str
    version: str
    integrity: str | None
    sha256: str | None
    layer: str
    withdrawn: bool


Key = tuple[str, str, str]


def key(ecosystem: str, name: str, version: str) -> Key:
    """Funkcja zwraca nazwy Pythona normalizowane jak w blokadzie `uv`."""
    return ecosystem, normalize_python_name(name) if ecosystem == "python" else name, version


def load_published(file: Path) -> dict[Key, PublishedRow]:
    """Ostatni wiersz dla pary nazwa–wersja rozstrzyga (wycofanie dopisuje nowy wiersz)."""
    rows: dict[Key, PublishedRow] = {}
    for number, raw in enumerate(file.read_text(encoding="utf-8").splitlines(), 1):
        if not raw.strip():
            continue
        try:
            data = json.loads(raw)
            row = PublishedRow(
                data["ecosystem"],
                data["name"],
                data["version"],
                data.get("integrity"),
                data.get("sha256"),
                data.get("layer", ""),
                bool(data.get("withdrawn", False)),
            )
        except (json.JSONDecodeError, KeyError) as error:
            raise ValueError(f"{file.name}, wiersz {number}: {error}") from error
        rows[key(row.ecosystem, row.name, row.version)] = row
    return rows


def premium_layer_names(published: dict[Key, PublishedRow]) -> dict[str, set[str]]:
    """Funkcja zwraca pakiety opublikowane z repozytoriów `layer = premium`, osobno dla
    ekosystemów."""
    result: dict[str, set[str]] = {"python": set(), "npm": set()}
    for row in published.values():
        if row.layer == "premium":
            result[row.ecosystem].add(key(row.ecosystem, row.name, "")[1])
    return result

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
