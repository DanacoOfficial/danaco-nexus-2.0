# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/agent-domain/src/nexus_agent/tools/program_sites.py
# Responsibility:   Implements program_sites.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl

"""Pliki strony użytkownika w katalogu roboczym programu i zapis zmian z powrotem do szkicu."""

from __future__ import annotations

import shutil
from pathlib import Path
from typing import Any

from nexus_agent.creative.site_rules import SiteError
from nexus_agent.creative.sites import site_store
from nexus_agent.engine.code_workspaces import account_project
from nexus_agent.tools.base import (
    ToolContext,
    ToolError,
)
from nexus_agent.tools.program_results import (
    PROJECT_DIRECTORY,
    SITE_DIRECTORY,
    _digest,
    _regular_files,
)


def _site_to_directory(ctx: ToolContext, address: str, directory: Path) -> dict[str, str]:
    """Kopia szkicu strony w ``strona/``; zwraca skróty plików, żeby rozpoznać zmiany programu."""
    store = site_store(ctx.settings, ctx.owner_id)
    try:
        store.meta(address)
        files = store.list_files(address)
    except SiteError as error:
        raise ToolError(f"{error} Adresy stron podaje site_list.") from error
    target = directory / SITE_DIRECTORY
    target.mkdir()
    draft = store.draft_dir(address)
    digests: dict[str, str] = {}
    for description in files:
        source, copy = draft / description["path"], target / description["path"]
        copy.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, copy)
        digests[description["path"]] = _digest(copy)
    return digests


def _account_project(ctx: ToolContext, name: str, directory: Path) -> Path:
    """Funkcja zwraca katalog projektu modułu Kod tego konta i pusty punkt montowania
    ``projekt/``."""
    path = account_project(ctx.settings, name, ctx.owner_id)
    if path is None:
        raise ToolError(f"Projekt „{name}” nie istnieje w module Kod.")
    (directory / PROJECT_DIRECTORY).mkdir()
    return path


def _site_from_directory(
    ctx: ToolContext, address: str, directory: Path, before: dict[str, str], command: str, code: int
) -> dict[str, Any]:
    """Zmiany programu w ``strona/`` wracają do szkicu przez magazyn stron.

    Magazyn pilnuje typów plików, rozmiaru i limitu strony tak samo jak przy site_write_file;
    plik, którego nie przyjmie, zostaje pominięty z powodem. Przed pierwszą zmianą zapisuje się
    wersja strony, więc każdą zmianę programu cofa jedno przywrócenie wersji.
    """
    root = directory / SITE_DIRECTORY
    after: dict[str, Path] = {}
    if root.is_dir():
        for path in _regular_files(root):
            after[path.relative_to(root).as_posix()] = path
    new = sorted(path for path in after if path not in before)
    changed = sorted(
        path for path in after if path in before and _digest(after[path]) != before[path]
    )
    deleted = sorted(path for path in before if path not in after)
    result: dict[str, Any] = {
        "adres": address,
        "nowe": new,
        "zmienione": changed,
        "usuniete": deleted,
        "zapisane": [],
        "pominiete": [],
        "wersja_przed": "",
    }
    if not (new or changed or deleted):
        return result
    if code != 0:
        # Skrypt, który wyczyścił strona/ i padł w połowie, zabrałby ze szkicu całą stronę
        # (w próbie na przedsionku: 87 plików). Zmiany wracają tylko po pracy bez błędu.
        result["niezapisane"] = (
            f"program zakończył się kodem {code} — szkic strony został bez zmian"
        )
        return result
    store = site_store(ctx.settings, ctx.owner_id)
    result["wersja_przed"] = store.snapshot(address, f"przed zmianami programu {command}")["id"]
    for path in [*changed, *new]:
        try:
            store.write_bytes(address, path, after[path].read_bytes())
            result["zapisane"].append(path)
        except SiteError as error:
            result["pominiete"].append({"plik": path, "powod": str(error)})
    for path in deleted:
        try:
            store.delete_file(address, path)
            result["zapisane"].append(path)
        except SiteError as error:
            result["pominiete"].append({"plik": path, "powod": str(error)})
    return result


def _site_changes_description(changes: dict[str, Any]) -> str:
    if not (changes["nowe"] or changes["zmienione"] or changes["usuniete"]):
        return f"strona {changes['adres']} bez zmian"
    if changes.get("niezapisane"):
        return f"strona {changes['adres']}: {changes['niezapisane']}"
    description = (
        f"strona {changes['adres']}: zmienione {len(changes['zmienione'])}, nowe "
        f"{len(changes['nowe'])}, "
        f"usunięte {len(changes['usuniete'])} (wersja przed zmianą: {changes['wersja_przed']})"
    )
    if changes["pominiete"]:
        description += f", pominięte {len(changes['pominiete'])}"
    return description

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
