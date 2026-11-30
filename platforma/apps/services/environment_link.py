# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
"""Dowiązanie `app` środowiska i punkty cofnięcia produkcji `rollback/1…20` i `bazowy`."""

from __future__ import annotations

import os
import re
from pathlib import Path

from nexus_releases.symlinks import bez_powtorzen, nazwa_wersji, poprzednie, przestaw

from .environments import BASE_LINK, PREVIOUS_LIMIT, Environment, ServicePaths

_NUMBER = re.compile(r"[0-9]+")


def current_version(paths: ServicePaths, env: Environment, code_id: str) -> str | None:
    return nazwa_wersji(paths.app_link(env, code_id))


def previous_versions(paths: ServicePaths, env: Environment, code_id: str) -> list[str]:
    directory = paths.previous_dir(env, code_id)
    return [] if directory is None else poprzednie(directory, 1, PREVIOUS_LIMIT)


def _relative(link: Path, target: Path) -> Path:
    """Cel dowiązania względem jego katalogu: `app` → `../../../releases/<element>/<wersja>/files`."""
    return Path(os.path.relpath(target, link.parent))


def _write_previous(
    paths: ServicePaths, env: Environment, code_id: str, versions: list[str]
) -> None:
    directory = paths.previous_dir(env, code_id)
    if directory is None:
        return
    directory.mkdir(parents=True, exist_ok=True)
    kept = versions[:PREVIOUS_LIMIT]
    for number, version in enumerate(kept, start=1):
        point = directory / str(number)
        przestaw(point, _relative(point, paths.release_files(code_id, version)))
    for entry in directory.iterdir():
        if entry.is_symlink() and _NUMBER.fullmatch(entry.name) and int(entry.name) > len(kept):
            entry.unlink()


def switch_link(paths: ServicePaths, env: Environment, code_id: str, version: str) -> str | None:
    """Kieruje `app` na wydanie jednym `rename(2)`; zwraca wersję stojącą tam dotychczas.

    Pierwsza wersja produkcji zostaje punktem `rollback/bazowy` i nie przesuwa się.

    Najpierw lista poprzednich, potem dowiązanie: przerwanie w połowie zostawia dowiązanie
    na starej wersji, a ta jest już na liście, więc cofnięcie nadal działa.
    """
    target = paths.release_files(code_id, version)
    link = paths.app_link(env, code_id)
    link.parent.mkdir(parents=True, exist_ok=True)
    before = nazwa_wersji(link)
    if before == version:
        return before
    history = bez_powtorzen([before, *previous_versions(paths, env, code_id)])
    _write_previous(paths, env, code_id, [old for old in history if old != version])
    _keep_base(paths, env, code_id, version)
    przestaw(link, _relative(link, target))
    return before


def _keep_base(paths: ServicePaths, env: Environment, code_id: str, version: str) -> None:
    directory = paths.previous_dir(env, code_id)
    if directory is None:
        return
    base = directory / BASE_LINK
    if not base.is_symlink():
        directory.mkdir(parents=True, exist_ok=True)
        przestaw(base, _relative(base, paths.release_files(code_id, version)))
