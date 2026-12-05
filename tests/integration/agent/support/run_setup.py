# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           tests/integration/agent/support/run_setup.py
# Responsibility:   Implements run_setup.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl

"""Przygotowanie przebiegu z atrapą Claude Code CLI i odczyt jego śladów."""

from __future__ import annotations

import json
import stat
import sys
import uuid
from pathlib import Path

import pytest
from nexus_agent.config import Settings
from nexus_agent.db import Conversation, Database, Message, Run, RunEvent, StoredFile
from nexus_agent.storage import FileStorage
from sqlalchemy import select

from support.scans import render_text_image, write_image

FAKE_CLAUDE = Path(__file__).resolve().parent.parent / "fake_claude.py"


def make_fake_cli(directory: Path) -> Path:
    """Funkcja tworzy plik wykonywalny ``claude``, który uruchamia atrapę interpreterem testów."""
    script = directory / "claude"
    script.write_text(
        f"#!/bin/sh\nexec '{sys.executable}' '{FAKE_CLAUDE}' \"$@\"\n", encoding="utf-8"
    )
    script.chmod(script.stat().st_mode | stat.S_IXUSR)
    return script


async def prepare(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    scenario: str = "tool",
    database_url: str | None = None,
) -> tuple[Settings, Database, uuid.UUID, uuid.UUID, str, Path]:
    data_dir = tmp_path / "data"
    url = database_url or f"sqlite+aiosqlite:///{(tmp_path / 'agent.db').as_posix()}"
    profile = tmp_path / "profil" / "claude"
    profile.mkdir(parents=True)
    (profile / "oauth-token").write_text("token-testowy\n", encoding="utf-8")
    log = tmp_path / "claude-calls.jsonl"
    # Serwer MCP (proces potomny atrapy CLI) czyta konfigurację ze środowiska.
    monkeypatch.setenv("DANACO_NEXUS_2_DATABASE_URL", url)
    monkeypatch.setenv("DANACO_NEXUS_2_DATA_DIR", str(data_dir))
    monkeypatch.setenv("FAKE_CLAUDE_SCENARIO", scenario)
    monkeypatch.setenv("FAKE_CLAUDE_LOG", str(log))
    monkeypatch.setenv("ANTHROPIC_API_KEY", "nie-powinien-trafic-do-cli")
    settings = Settings(
        data_dir=data_dir,
        database_url=url,
        claude_bin=str(make_fake_cli(tmp_path)),
        claude_profile_dir=profile,
        run_timeout_minutes=5,
        # Tu sprawdzamy przebieg agenta, a nie piaskownicę: atrapa CLI jest skryptem
        # w katalogu tymczasowym i pisze obok siebie dziennik wywołań, więc w zamkniętej
        # przestrzeni montowań nie miałaby jak działać. Piaskownicę sprawdza
        # `test_piaskownica.py`, a jej wpięcie w polecenie — `test_polecenie_cli_*` niżej.
        sandbox_enabled=False,
    )
    database = Database(url)
    await database.create_schema()
    storage = FileStorage(settings.files_dir)
    image_path = write_image(tmp_path / "skan.jpg", render_text_image(dpi=60))
    with image_path.open("rb") as handle:
        file_id, relative, size, digest = storage.save_stream(handle, "skan.jpg", 10**8)
    conversation = Conversation(id=uuid.uuid4())
    async with database.session() as session:
        session.add(conversation)
        await session.flush()
        session.add(
            StoredFile(
                id=file_id,
                conversation_id=conversation.id,
                origin="upload",
                name="skan.jpg",
                mime="image/jpeg",
                size=size,
                sha256=digest,
                storage_path=relative,
            )
        )
    run_id = await add_run(database, conversation.id, f"Zamień na PNG\nfile_id: {file_id}")
    return settings, database, conversation.id, run_id, str(file_id), log


async def add_run(database: Database, conversation_id: uuid.UUID, text: str) -> uuid.UUID:
    run = Run(conversation_id=conversation_id)
    async with database.session() as session:
        session.add(run)
        await session.flush()
        session.add(
            Message(
                conversation_id=conversation_id,
                run_id=run.id,
                role="user",
                kind="user",
                content=[{"type": "text", "text": text}],
                meta={"text": text},
            )
        )
    return run.id


def calls(log: Path) -> list[dict]:
    return [json.loads(line) for line in log.read_text(encoding="utf-8").splitlines()]


async def events(database: Database, run_id: uuid.UUID) -> list[RunEvent]:
    async with database.session() as session:
        return list(
            (
                await session.scalars(
                    select(RunEvent).where(RunEvent.run_id == run_id).order_by(RunEvent.id)
                )
            ).all()
        )

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
