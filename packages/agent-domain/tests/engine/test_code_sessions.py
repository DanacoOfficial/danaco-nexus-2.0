# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/agent-domain/tests/engine/test_code_sessions.py
# Responsibility:   Implements test_code_sessions.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0
# License:          see the LICENSE file or https://www.danaco-group.pl

"""Sesje modułu Kod: drzewa robocze git, scalanie z konfliktami i blokada wspólnego drzewa."""

from __future__ import annotations

import asyncio
import uuid
from collections.abc import AsyncIterator
from pathlib import Path

import pytest

from nexus_agent.config import Settings
from nexus_agent.db import Conversation, Database, Run
from nexus_agent.engine import code_sessions as sessions
from nexus_agent.engine.code_sessions import SessionError

OWNER = uuid.uuid4()


@pytest.fixture
def settings(tmp_path: Path) -> Settings:
    return Settings(data_dir=tmp_path / "data")


async def _git(settings: Settings, cwd: Path, *arguments: str) -> str:
    code, output, error = await sessions.git(settings, cwd, *arguments)
    assert code == 0, error
    return output


@pytest.fixture
async def project(tmp_path: Path, settings: Settings) -> Path:
    root = tmp_path / "project"
    root.mkdir()
    await _git(settings, root, "init", "-q", "-b", "main")
    (root / "app.txt").write_text("one\n", encoding="utf-8")
    await _git(settings, root, "add", "-A")
    await _git(settings, root, "commit", "-q", "-m", "start")
    return root


async def test_project_branch_requires_repository_branch_and_commit(
    settings: Settings, tmp_path: Path
) -> None:
    empty = tmp_path / "empty"
    empty.mkdir()
    with pytest.raises(SessionError, match="nie ma repozytorium"):
        await sessions.project_branch(settings, empty)
    await _git(settings, empty, "init", "-q", "-b", "main")
    with pytest.raises(SessionError, match="commitu"):
        await sessions.project_branch(settings, empty)


async def test_detached_project_is_refused(settings: Settings, project: Path) -> None:
    await _git(settings, project, "checkout", "-q", "--detach")
    with pytest.raises(SessionError, match="żadnej gałęzi"):
        await sessions.project_branch(settings, project)


async def test_tree_lifecycle_and_merge(settings: Settings, project: Path) -> None:
    identifier = uuid.uuid4()
    meta = await sessions.create_tree(settings, project, identifier)
    assert meta == {
        "galaz": sessions.session_branch(identifier),
        "drzewo": sessions.session_tree(identifier),
        "galaz_bazowa": "main",
    }
    tree = sessions.tree_path(project, meta)
    assert tree is not None and (tree / "app.txt").is_file()
    assert ".nexus-sesje/" in (project / ".git" / "info" / "exclude").read_text(
        encoding="utf-8"
    )
    assert (await _git(settings, project, "status", "--porcelain")).strip() == ""

    (tree / "app.txt").write_text("two\n", encoding="utf-8")
    result = await sessions.scal(settings, project, meta, "Poprawka")
    assert result == {
        "scalono": True,
        "konflikty": [],
        "galaz": meta["galaz"],
        "galaz_bazowa": "main",
    }
    assert (project / "app.txt").read_text(encoding="utf-8") == "two\n"
    assert "Scalenie sesji" in await _git(settings, project, "log", "-1", "--format=%s")

    await sessions.delete_tree(settings, project, meta)
    assert not tree.exists()
    assert meta["galaz"] not in await _git(settings, project, "branch", "--list")
    await sessions.delete_tree(settings, project, meta)


async def test_merge_conflict_is_aborted_with_file_list(
    settings: Settings, project: Path
) -> None:
    meta = await sessions.create_tree(settings, project, uuid.uuid4())
    tree = sessions.tree_path(project, meta)
    assert tree is not None
    (tree / "app.txt").write_text("session\n", encoding="utf-8")
    (project / "app.txt").write_text("project\n", encoding="utf-8")
    await _git(settings, project, "commit", "-q", "-am", "project change")
    result = await sessions.scal(settings, project, meta, "Konflikt")
    assert result["scalono"] is False and result["konflikty"] == ["app.txt"]
    assert (await _git(settings, project, "status", "--porcelain")).strip() == ""


async def test_merge_blocked_by_uncommitted_project_changes(
    settings: Settings, project: Path
) -> None:
    meta = await sessions.create_tree(settings, project, uuid.uuid4())
    tree = sessions.tree_path(project, meta)
    assert tree is not None
    (tree / "app.txt").write_text("session\n", encoding="utf-8")
    (project / "app.txt").write_text("local\n", encoding="utf-8")
    result = await sessions.scal(settings, project, meta, "Kolizja")
    assert (
        result["scalono"] is False
        and result["konflikty"] == []
        and "Zatwierdź" in result["komunikat"]
    )


async def test_merge_refuses_other_branch_and_shared_tree(
    settings: Settings, project: Path
) -> None:
    meta = await sessions.create_tree(settings, project, uuid.uuid4())
    await _git(settings, project, "checkout", "-q", "-b", "other")
    with pytest.raises(SessionError, match="„other”"):
        await sessions.scal(settings, project, meta, "x")
    with pytest.raises(SessionError, match="wspólnym drzewie"):
        await sessions.scal(settings, project, {}, "x")


async def test_create_tree_reports_git_error(settings: Settings, project: Path) -> None:
    identifier = uuid.uuid4()
    await sessions.create_tree(settings, project, identifier)
    with pytest.raises(SessionError, match="drzewa roboczego"):
        await sessions.create_tree(settings, project, identifier)


def test_tree_path_rejects_foreign_or_missing_trees(tmp_path: Path) -> None:
    assert sessions.tree_path(tmp_path, None) is None
    for relative in ("src", ".nexus-sesje/../../etc"):
        with pytest.raises(SessionError, match="niepoprawne"):
            sessions.tree_path(tmp_path, {"drzewo": relative})
    with pytest.raises(SessionError, match="nie istnieje"):
        sessions.tree_path(tmp_path, {"drzewo": ".nexus-sesje/brak"})


async def test_delete_tree_ignores_foreign_paths(
    settings: Settings, tmp_path: Path
) -> None:
    keep = tmp_path / "keep"
    keep.mkdir()
    await sessions.delete_tree(settings, tmp_path, {"drzewo": "keep"})
    await sessions.delete_tree(
        settings, tmp_path, {"drzewo": ".nexus-sesje/../../keep"}
    )
    await sessions.delete_tree(
        settings, tmp_path / "missing", {"drzewo": ".nexus-sesje/x"}
    )
    assert keep.is_dir()
    plain = tmp_path / ".nexus-sesje" / "x"
    plain.mkdir(parents=True)
    await sessions.delete_tree(settings, tmp_path, {"drzewo": ".nexus-sesje/x"})
    assert not plain.exists()


async def test_git_time_limit(
    settings: Settings, project: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(sessions, "GIT_TIME_LIMIT_S", 0.000001)
    with pytest.raises(SessionError, match="limit czasu"):
        await sessions.git(settings, project, "log")


def test_project_lock_and_messages(tmp_path: Path) -> None:
    assert sessions.project_lock(tmp_path) is sessions.project_lock(tmp_path / ".")
    assert isinstance(sessions.project_lock(tmp_path), asyncio.Lock)
    assert "„Sklep”" in sessions.locks_message(Conversation(title="Sklep"))


@pytest.fixture
async def database(tmp_path: Path) -> AsyncIterator[Database]:
    db = Database(f"sqlite+aiosqlite:///{(tmp_path / 'sessions.db').as_posix()}")
    await db.create_schema()
    yield db
    await db.engine.dispose()


async def test_session_blocking_only_for_shared_tree_runs(database: Database) -> None:
    async def conversation(
        meta: dict[str, str], status: str, owner: uuid.UUID = OWNER
    ) -> Conversation:
        record = Conversation(owner_id=owner, meta=meta)
        async with database.session() as session:
            session.add(record)
            await session.flush()
            session.add(Run(conversation_id=record.id, status=status))
        return record

    code = {"mode": "code", "workspace": "shop"}
    await conversation({**code, "drzewo": ".nexus-sesje/a"}, "running")
    await conversation(code, "done")
    await conversation({"mode": "chat", "workspace": "shop"}, "running")
    await conversation(code, "running", owner=uuid.uuid4())
    assert await sessions.session_blocking(database, OWNER, "shop") is None
    blocking = await conversation(code, "queued")
    assert (await sessions.session_blocking(database, OWNER, "shop")).id == blocking.id
    assert (
        await sessions.session_blocking(database, OWNER, "shop", skip=blocking.id)
        is None
    )
    assert await sessions.session_blocking(database, OWNER, "other") is None


# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
