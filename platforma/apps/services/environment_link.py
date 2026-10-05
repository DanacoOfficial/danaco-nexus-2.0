"""Dowiązanie `app` środowiska składnika i lista poprzednich wersji `previous/1…5`."""

from __future__ import annotations

import re

from nexus_releases.symlinks import bez_powtorzen, nazwa_wersji, poprzednie, przestaw

from .environments import PREVIOUS_LIMIT, Environment, ServicePaths

_NUMBER = re.compile(r"[0-9]+")


def current_version(paths: ServicePaths, env: Environment, code_id: str) -> str | None:
    return nazwa_wersji(paths.app_link(env, code_id))


def previous_versions(paths: ServicePaths, env: Environment, code_id: str) -> list[str]:
    return poprzednie(paths.previous_dir(env, code_id), 1, PREVIOUS_LIMIT)


def _write_previous(
    paths: ServicePaths, env: Environment, code_id: str, versions: list[str]
) -> None:
    directory = paths.previous_dir(env, code_id)
    directory.mkdir(parents=True, exist_ok=True)
    kept = versions[:PREVIOUS_LIMIT]
    for number, version in enumerate(kept, start=1):
        przestaw(directory / str(number), paths.release_files(code_id, version))
    for entry in directory.iterdir():
        if entry.is_symlink() and _NUMBER.fullmatch(entry.name) and int(entry.name) > len(kept):
            entry.unlink()


def switch_link(paths: ServicePaths, env: Environment, code_id: str, version: str) -> str | None:
    """Kieruje `app` na wydanie jednym `rename(2)`; zwraca wersję stojącą tam dotychczas.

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
    przestaw(link, target)
    return before
