"""Kontekst narzędzi z plikami rejestrowanymi w pamięci (bez bazy danych)."""

from __future__ import annotations

import threading
import uuid
from pathlib import Path

from nexus_agent.config import Settings
from nexus_agent.storage import guess_mime
from nexus_agent.tools.base import FileRef, ToolContext, ToolError


class ToolHarness:
    """Kontekst narzędzi z plikami rejestrowanymi w pamięci (bez bazy danych)."""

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
