# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
"""Źródło wersji środowiska: podpisany zamek ekosystemu (test, production) albo kanał staging."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from nexus_releases.channels import biezaca_wersja
from nexus_releases.storage import magazyn_skladnika

from .environments import Environment, ServicePaths
from .errors import SwitchError
from .release_check import Runner, assert_immutable, run_command, verify_signature

LOCK_FILE_NAME = "components.lock.json"
ACCEPTED_EVENT = "platform.release.accepted"


def _ecosystem_lock(paths: ServicePaths, lock: Path) -> Path:
    resolved = lock.resolve()
    versions = paths.ecosystem_versions().resolve()
    if resolved.name != LOCK_FILE_NAME or resolved.parent.parent != versions:
        raise SwitchError(f"zamek musi leżeć w {versions}/<wersja>/{LOCK_FILE_NAME}")
    return resolved


def verify_lock(
    paths: ServicePaths,
    code_id: str,
    version: str,
    lock: Path | None,
    run: Runner = run_command,
    trusted_uid: int = 0,
) -> None:
    """Środowiska test i production przyjmują wyłącznie wersję wpisaną w podpisanym zamku."""
    if lock is None:
        raise SwitchError("środowisko test i production wymaga zamka (--lock)")
    resolved = _ecosystem_lock(paths, lock)
    assert_immutable(resolved.parent, trusted_uid)
    verify_signature(paths, resolved, run)
    try:
        components: dict[str, Any] = json.loads(resolved.read_text(encoding="utf-8"))["components"]
    except (OSError, KeyError, TypeError, json.JSONDecodeError) as error:
        raise SwitchError(f"{resolved}: zamek bez poprawnej sekcji components") from error
    entry = components.get(code_id)
    if not isinstance(entry, dict) or entry.get("version") != version:
        locked = entry.get("version") if isinstance(entry, dict) else None
        raise SwitchError(
            f"zamek wskazuje dla {code_id} wersję {locked or 'brak wpisu'}, a podano {version}"
        )


def _accepted(events_log: Path, code_id: str, version: str) -> bool:
    try:
        lines = events_log.read_text(encoding="utf-8").splitlines()
    except OSError as error:
        raise SwitchError(f"dziennik zdarzeń rejestru nie do odczytu ({error})") from error
    for line in lines:
        try:
            event = json.loads(line)
        except json.JSONDecodeError:
            continue
        data = event.get("data") if isinstance(event, dict) else None
        if (
            event.get("type") == ACCEPTED_EVENT
            and isinstance(data, dict)
            and (data.get("component"), data.get("version")) == (code_id, version)
        ):
            return True
    return False


def verify_staging(paths: ServicePaths, code_id: str, version: str) -> None:
    """Przedsionek przyjmuje wersję przyjętą do rejestru i wskazaną kanałem `staging`."""
    store = magazyn_skladnika(paths.releases, code_id, paths.locks)
    channel = biezaca_wersja(store, "staging")
    if channel != version:
        raise SwitchError(f"kanał staging składnika {code_id} wskazuje {channel or 'nic'}")
    if not _accepted(paths.events_log(), code_id, version):
        raise SwitchError(f"wersja {version} nie ma zdarzenia {ACCEPTED_EVENT} w dzienniku")


def verify_source(
    paths: ServicePaths,
    env: Environment,
    code_id: str,
    version: str,
    lock: Path | None,
    run: Runner = run_command,
    trusted_uid: int = 0,
) -> None:
    """Źródło wersji środowiska: zamek ekosystemu (test, production) albo kanał staging."""
    if env.name == "staging":
        verify_staging(paths, code_id, version)
    else:
        verify_lock(paths, code_id, version, lock, run, trusted_uid)
