# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           tests/integration/agent/support/harness.py
# Responsibility:   Implements harness.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl

"""Moduł dostarcza kontekst narzędzi z plikami rejestrowanymi w pamięci (bez bazy danych)."""

from __future__ import annotations

import threading
import uuid
from pathlib import Path

from nexus_agent.config import Settings
from nexus_agent.storage import guess_mime
from nexus_agent.tools.base import FileRef, ToolContext, ToolError


class ToolHarness:
    """Klasa jest kontekstem narzędzi z plikami rejestrowanymi w pamięci (bez bazy danych)."""

    def __init__(self, root: Path) -> None:
        self.settings = Settings(
            data_dir=root / "data", database_url="sqlite+aiosqlite:///:memory:"
        )
        self.files: dict[uuid.UUID, FileRef] = {}
        self.progress: list[str] = []
        self.indexed: list[uuid.UUID] = []
        self.cancel = threading.Event()

    def add(self, path: Path, name: str | None = None) -> str:
        file_id = uuid.uuid4()
        name = name or path.name
        self.files[file_id] = FileRef(
            file_id, name, guess_mime(name), path.stat().st_size, path, {}
        )
        return str(file_id)

    def _resolve(self, file_id: uuid.UUID) -> FileRef:
        if file_id not in self.files:
            raise ToolError(f"Plik {file_id} nie istnieje.")
        return self.files[file_id]

    def context(self) -> ToolContext:
        return ToolContext(
            self.settings,
            uuid.uuid4(),
            resolve_file=self._resolve,
            cancel=self.cancel,
            progress=self.progress.append,
            mark_indexed=self.indexed.append,
        )

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
