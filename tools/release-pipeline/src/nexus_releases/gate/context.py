# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           tools/release-pipeline/src/nexus_releases/gate/context.py
# Responsibility:   Implements context.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Dane wspólne kontroli jednego przebiegu kontroli jakości."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from .run import run_command

EVENTS = ("pr", "push")


@dataclass(frozen=True)
class Context:
    directory: Path
    profiles: frozenset[str]
    release: dict[str, Any]
    event: str
    local: bool
    work_dir: Path
    tool_versions: dict[str, Any]
    free_list: dict[str, Any]
    published_jsonl: Path | None = None
    test_timeout_s: int = 900
    temporary_before: frozenset[str] = frozenset()
    releases_dir: Path | None = None
    platform_contracts: Path | None = None
    #: Pole zawiera wyniki wspólne kontroli jednego przebiegu (na przykład kontrola „Testy” dla.
    #: kontroli „Liczba testów” i „Pokrycie”)
    shared: dict[str, Any] = field(default_factory=dict)

    @property
    def layer(self) -> str:
        return str(self.release["layer"])

    @property
    def kinds(self) -> frozenset[str]:
        return frozenset(self.release.get("kinds", []))

    @property
    def repository(self) -> str:
        return str(self.release.get("repository", f"nexus-{self.release['id']}"))

    def tracked(self, *patterns: str) -> list[Path]:
        """Funkcja zwraca pliki śledzone przez git pasujące do wzorców (składnia `git ls-files`)."""
        result = run_command(["git", "ls-files", "-z", "--", *patterns], self.directory, limit_s=60)
        return [self.directory / name for name in result.output.split("\0") if name]

    def relative(self, path: Path) -> str:
        return path.relative_to(self.directory).as_posix()

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
