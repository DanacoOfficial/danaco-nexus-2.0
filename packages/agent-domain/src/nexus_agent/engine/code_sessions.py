# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/agent-domain/src/nexus_agent/engine/code_sessions.py
# Responsibility:   Implements code_sessions.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl

"""Sesje Kodu w jednym projekcie: wspólne drzewo z blokadą albo osobne drzewo robocze (karta 7.6).

Dwie sesje agenta w tym samym katalogu nadpisywałyby sobie pliki, więc użytkownik wybiera przy
zakładaniu drugiej sesji jeden z dwóch trybów (decyzja 2.2):

* ``wspolne`` – „jedna sesja na jednej gałęzi”: wszystkie sesje pracują w katalogu projektu,
  a zapis jest zablokowany, dopóki trwa przebieg innej sesji (``blokujaca_sesja``);
* ``drzewo`` – „nowe drzewo robocze”: sesja dostaje ``git worktree`` w
  ``<projekt>/.nexus-sesje/<id>``
  i gałąź ``nexus/sesja-<skrót>``; wynik wraca do gałęzi projektu przez ``scal``.

Metadane rozmowy (``Conversation.meta``): ``tryb``, ``galaz``, ``galaz_bazowa`` i ``drzewo`` –
ścieżka drzewa *względna* wobec katalogu projektu (serwer nie wystawia klientowi swoich ścieżek).
"""

from __future__ import annotations

import asyncio
import os
import shutil
import uuid
from collections.abc import Mapping
from pathlib import Path
from typing import Any

from sqlalchemy import select

from nexus_agent.config import Settings
from nexus_agent.db import Conversation, Database, Run
from nexus_agent.engine.code_workspaces import WorkspaceError, safe_path

SESSION_DIRECTORY = ".nexus-sesje"
BRANCHES_PREFIX = "nexus/sesja-"
MODES = ("wspolne", "drzewo")
ACTIVE_STATUSES = ("queued", "running")
GIT_TIME_LIMIT_S = 60

#: Git w projekcie, w którym agent ma prawo zapisu, nie może uruchamiać jego haków i pomocników:
#: to kod napisany przez sesję, a scalanie i tworzenie drzew wykonuje serwer poza piaskownicą.
SAFE_GIT = (
    "-c",
    "core.quotepath=off",
    "-c",
    "core.hooksPath=/dev/null",
    "-c",
    "core.fsmonitor=false",
    "-c",
    "commit.gpgsign=false",
)

_locks: dict[str, asyncio.Lock] = {}


class SessionError(ValueError):
    """Operacja na sesji Kodu niemożliwa; komunikat jest po polsku i trafia do klienta."""


def project_lock(root: Path) -> asyncio.Lock:
    """Jeden zamek na projekt: równoległe ``worktree add`` i ``merge`` zderzałyby się na
    ``index.lock``."""
    return _locks.setdefault(str(root.resolve()), asyncio.Lock())


def session_branch(identifier: uuid.UUID) -> str:
    return f"{BRANCHES_PREFIX}{identifier.hex[:8]}"


def session_tree(identifier: uuid.UUID) -> str:
    """Funkcja zwraca ścieżkę drzewa sesji względem katalogu projektu."""
    return f"{SESSION_DIRECTORY}/{identifier}"


def tree_path(root: Path, meta: Mapping[str, Any] | None) -> Path | None:
    """Funkcja zwraca katalog drzewa roboczego sesji z metadanych rozmowy; ``None`` dla sesji we
    wspólnym drzewie.

    Ścieżka przechodzi przez ``safe_path`` i musi leżeć w ``.nexus-sesje`` – uszkodzone albo
    podmienione
    metadane nie wskażą agentowi katalogu spoza projektu.
    """
    relative = str((meta or {}).get("drzewo") or "")
    if not relative:
        return None
    if not relative.startswith(f"{SESSION_DIRECTORY}/"):
        raise SessionError("Metadane sesji wskazują niepoprawne drzewo robocze.")
    try:
        target = safe_path(root, relative)
    except WorkspaceError as error:
        raise SessionError("Metadane sesji wskazują niepoprawne drzewo robocze.") from error
    if not target.is_dir():
        raise SessionError("Drzewo robocze tej sesji nie istnieje. Załóż nową sesję.")
    return target


def git_environment(settings: Settings) -> dict[str, str]:
    env = dict(os.environ)
    env.update(
        {
            "GIT_TERMINAL_PROMPT": "0",
            "GIT_ASKPASS": "",
            "SSH_ASKPASS": "",
            "GIT_AUTHOR_NAME": settings.code_git_name,
            "GIT_AUTHOR_EMAIL": settings.code_git_email,
            "GIT_COMMITTER_NAME": settings.code_git_name,
            "GIT_COMMITTER_EMAIL": settings.code_git_email,
            "LC_ALL": "C.UTF-8",
        }
    )
    return env


async def git(settings: Settings, cwd: Path, *arguments: str) -> tuple[int, str, str]:
    """Git bez powłoki i bez haków; zwraca kod wyjścia, stdout i stderr."""
    process = await asyncio.create_subprocess_exec(
        "git",
        *SAFE_GIT,
        *arguments,
        cwd=cwd,
        env=git_environment(settings),
        stdin=asyncio.subprocess.DEVNULL,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE,
    )
    try:
        output, errors = await asyncio.wait_for(process.communicate(), GIT_TIME_LIMIT_S)
    except TimeoutError:
        process.kill()
        await process.wait()
        raise SessionError("Polecenie git przekroczyło limit czasu.") from None
    return (
        process.returncode or 0,
        output.decode("utf-8", "replace"),
        errors.decode("utf-8", "replace").strip(),
    )


async def project_branch(settings: Settings, root: Path) -> str:
    """Bieżąca gałąź katalogu projektu; błąd, gdy projekt nie ma gałęzi z commitem."""
    if not (root / ".git").is_dir():
        raise SessionError("Projekt nie ma repozytorium git – osobne drzewo robocze wymaga git.")
    code, output, _ = await git(settings, root, "symbolic-ref", "--short", "-q", "HEAD")
    branch = output.strip()
    if code != 0 or not branch:
        raise SessionError(
            "Projekt nie jest na żadnej gałęzi – przełącz się na gałąź i spróbuj ponownie."
        )
    code, _, _ = await git(settings, root, "rev-parse", "--verify", "-q", "HEAD")
    if code != 0:
        raise SessionError(
            "Projekt nie ma jeszcze żadnego commitu – zatwierdź zmiany i spróbuj ponownie."
        )
    return branch


def _exclude_session_directory(root: Path) -> None:
    """Dopisuje ``.nexus-sesje/`` do lokalnych wykluczeń repozytorium (poza historią i ``git
    status``)."""
    file = root / ".git" / "info" / "exclude"
    file.parent.mkdir(parents=True, exist_ok=True)
    content = file.read_text(encoding="utf-8") if file.is_file() else ""
    entry = f"{SESSION_DIRECTORY}/"
    if entry not in content.splitlines():
        file.write_text(
            content + ("" if not content or content.endswith("\n") else "\n") + entry + "\n",
            encoding="utf-8",
        )


async def create_tree(settings: Settings, root: Path, identifier: uuid.UUID) -> dict[str, str]:
    """Funkcja wykonuje ``git worktree add`` z nową gałęzią sesji, startującą z bieżącego commitu
    projektu.

    Zmiany niezatwierdzone we wspólnym drzewie nie wchodzą do nowego drzewa – zaczyna ono od
    ostatniego commitu gałęzi projektu.
    """
    async with project_lock(root):
        database = await project_branch(settings, root)
        await asyncio.to_thread(_exclude_session_directory, root)
        branch = session_branch(identifier)
        relative = session_tree(identifier)
        (root / SESSION_DIRECTORY).mkdir(exist_ok=True)
        code, _, error = await git(
            settings, root, "worktree", "add", "-b", branch, relative, "HEAD"
        )
        if code != 0:
            raise SessionError(
                f"Nie udało się założyć drzewa roboczego: {error[-200:] or 'błąd git'}"
            )
    return {"galaz": branch, "drzewo": relative, "galaz_bazowa": database}


async def delete_tree(settings: Settings, root: Path, meta: Mapping[str, Any] | None) -> None:
    """Usuwa drzewo robocze sesji i jej gałąź; brak drzewa albo gałęzi nie jest błędem."""
    relative = str((meta or {}).get("drzewo") or "")
    branch = str((meta or {}).get("galaz") or "")
    if not relative.startswith(f"{SESSION_DIRECTORY}/") or not root.is_dir():
        return
    async with project_lock(root):
        try:
            target = safe_path(root, relative)
        except WorkspaceError:
            return
        if (root / ".git").is_dir():
            await git(settings, root, "worktree", "remove", "--force", str(target))
        if target.exists():
            await asyncio.to_thread(shutil.rmtree, target, True)
        if (root / ".git").is_dir():
            await git(settings, root, "worktree", "prune")
            if branch.startswith(BRANCHES_PREFIX):
                await git(settings, root, "branch", "-D", branch)


async def scal(
    settings: Settings, root: Path, meta: Mapping[str, Any], title: str
) -> dict[str, Any]:
    """Scala gałąź sesji do gałęzi projektu (``merge --no-ff``); przy konflikcie przerywa i podaje
    pliki.

    Niezatwierdzone zmiany w drzewie sesji są najpierw zatwierdzane, żeby scalenie objęło
    wszystko, co sesja zrobiła.
    """
    target = tree_path(root, meta)
    branch = str(meta.get("galaz") or "")
    if target is None or not branch.startswith(BRANCHES_PREFIX):
        raise SessionError("Ta sesja pracuje we wspólnym drzewie – nie ma czego scalać.")
    async with project_lock(root):
        database = await project_branch(settings, root)
        expected = str(meta.get("galaz_bazowa") or database)
        if database != expected:
            raise SessionError(
                f"Projekt jest teraz na gałęzi „{database}”, a sesja została założona z "
                f"„{expected}”. "
                f"Przełącz projekt na „{expected}” i spróbuj ponownie."
            )
        _, state, _ = await git(settings, target, "status", "--porcelain")
        if state.strip():
            await git(settings, target, "add", "-A")
            code, _, error = await git(
                settings, target, "commit", "-q", "-m", f"Zmiany sesji „{title}”"
            )
            if code != 0:
                raise SessionError(
                    f"Nie udało się zatwierdzić zmian sesji: {error[-200:] or 'błąd git'}"
                )
        code, _, error = await git(
            settings, root, "merge", "--no-ff", "-m", f"Scalenie sesji „{title}”", branch
        )
        if code == 0:
            return {"scalono": True, "konflikty": [], "galaz": branch, "galaz_bazowa": database}
        _, list_, _ = await git(settings, root, "diff", "--name-only", "--diff-filter=U", "-z")
        conflicts = [path for path in list_.split("\x00") if path]
        await git(settings, root, "merge", "--abort")
        result: dict[str, Any] = {
            "scalono": False,
            "konflikty": conflicts,
            "galaz": branch,
            "galaz_bazowa": database,
        }
        if not conflicts:
            result["komunikat"] = "Scalenie się nie powiodło – zmiany w katalogu projektu \
kolidują ze scalanymi \
plikami. Zatwierdź je albo cofnij i spróbuj ponownie."
        return result


async def session_blocking(
    database: Database, owner: uuid.UUID, workspace: str, skip: uuid.UUID | None = None
) -> Conversation | None:
    """Sesja z trwającym przebiegiem, która pisze do wspólnego drzewa projektu (albo ``None``).

    Sesje z osobnym drzewem nie blokują – piszą gdzie indziej.
    """
    async with database.session() as session:
        query = (
            select(Conversation)
            .join(Run, Run.conversation_id == Conversation.id)
            .where(Conversation.owner_id == owner, Run.status.in_(ACTIVE_STATUSES))
            .order_by(Conversation.updated_at.desc())
        )
        conversations = (await session.scalars(query)).unique().all()
    for conversation in conversations:
        meta = conversation.meta or {}
        if (
            conversation.id == skip
            or meta.get("workspace") != workspace
            or meta.get("mode") != "code"
        ):
            continue
        if not meta.get("drzewo"):
            return conversation
    return None


def locks_message(conversation: Conversation) -> str:
    return (
        f"W projekcie pracuje sesja „{conversation.title}”. Zmiany będą możliwe po zakończeniu jej "
        f"przebiegu."
    )

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
