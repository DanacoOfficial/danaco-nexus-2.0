# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           tools/release-pipeline/tests/release/helpers.py
# Responsibility:   Implements helpers.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Pomocnicze elementy testów artefaktu i przyjęcia: hasło próbne, odpowiedzi GitHuba i git."""

from __future__ import annotations

import subprocess
from pathlib import Path
from typing import Any

PASSWORD = "haslo-probne"  # noqa: S105  klucz jednorazowy tylko dla testów


class FakeGithub:
    """Odpowiada jak GitHub: wskazany commit należy do scalonego PR numer `number`."""

    def __init__(self, number: int | None = 41) -> None:
        self.number = number
        self.calls: list[tuple[str, str]] = []

    def commit_pull_requests(self, repository: str, commit: str) -> list[dict[str, Any]]:
        self.calls.append((repository, commit))
        if self.number is None:
            return []
        return [
            {"number": self.number, "merged_at": "2026-11-18T10:00:00Z", "base": {"ref": "main"}}
        ]


def git(directory: Path, *arguments: str) -> str:
    result = subprocess.run(
        ["git", "-c", "user.name=Test", "-c", "user.email=test@example.org", *arguments],
        cwd=directory,
        check=True,
        capture_output=True,
        text=True,
    )
    return result.stdout.strip()

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
