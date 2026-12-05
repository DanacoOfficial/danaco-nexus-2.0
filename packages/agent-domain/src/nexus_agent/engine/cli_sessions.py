# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/agent-domain/src/nexus_agent/engine/cli_sessions.py
# Responsibility:   Implements cli_sessions.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl

"""Zapis sesji CLI na koncie: katalogi, wyszukiwanie, przenoszenie i usuwanie."""

from __future__ import annotations

import logging
import shutil
import uuid
from pathlib import Path

logger = logging.getLogger(__name__)


#: Katalog konfiguracji CLI kont Nexusa w profilu: ``<profil>/konta/k<id konta>``
#: (``CLAUDE_CONFIG_DIR``).
PROFILE_ACCOUNT_DIRECTORY = "konta"


def account_key(owner: uuid.UUID) -> str:
    """Nazwa katalogu konta w profilu CLI i katalogu projektu sesji
    (``CLAUDE_CODE_PROJECT_DIR_NAME``).

    ``k`` i 32 znaki szesnastkowe: mieści się w ograniczeniu CLI (1–64 znaki ``[A-Za-z0-9_-]``).
    """
    return f"k{owner.hex}"


def account_config_directory(profile: Path, owner: uuid.UUID) -> Path:
    """``CLAUDE_CONFIG_DIR`` konta: ustawienia, stan i zapisy sesji CLI tylko tego accounts."""
    return profile / PROFILE_ACCOUNT_DIRECTORY / account_key(owner)


def account_session_directory(profile: Path, owner: uuid.UUID) -> Path:
    """Katalog zapisów sesji CLI konta
    (``<CLAUDE_CONFIG_DIR>/projects/<CLAUDE_CODE_PROJECT_DIR_NAME>``).

    CLI zapisuje sesje w katalogu nazwanym zmienną ``CLAUDE_CODE_PROJECT_DIR_NAME`` zamiast nazwy
    wyliczanej z katalogu roboczego, więc wszystkie sesje konta — rozmowy i projekty Kod — leżą
    w jednym miejscu, a cudzych w nim nie ma.
    """
    return account_config_directory(profile, owner) / "projects" / account_key(owner)


def find_session_file(profile: Path, session_id: str) -> Path | None:
    """Plik zapisanej sesji CLI lub ``None``.

    Szuka w katalogach kont (``<profil>/konta/*/projects/*/<id>.jsonl``) i w układzie sprzed
    rozdzielenia kont (``<profil>/projects/*/<id>.jsonl``), z którego ``przenies_sesje`` przenosi
    rozmowę przy jej następnej turze.
    """
    for pattern in (
        f"{PROFILE_ACCOUNT_DIRECTORY}/*/projects/*/{session_id}.jsonl",
        f"projects/*/{session_id}.jsonl",
    ):
        found = next(profile.glob(pattern), None)
        if found is not None:
            return found
    return None


def move_sessions(profile: Path, session_id: str, owner: uuid.UUID) -> Path | None:
    """Zapis sesji w katalogu konta: przenosi go tam z innego miejsca profilu (stary układ).

    Razem z plikiem ``<id>.jsonl`` przenosi się katalog ``<id>/`` (zapisy podagentów, duże wyniki
    narzędzi). Zwraca ścieżkę zapisu w katalogu konta albo ``None``, gdy zapisu nie ma.
    """
    file = find_session_file(profile, session_id)
    if file is None:
        return None
    destination = account_session_directory(profile, owner)
    if file.parent == destination:
        return file
    destination.mkdir(parents=True, exist_ok=True)
    directory = file.with_suffix("")
    if directory.is_dir():
        shutil.move(str(directory), str(destination / directory.name))
    new = destination / file.name
    shutil.move(str(file), str(new))
    logger.info(
        "Zapis sesji CLI %s przeniesiony do katalogu konta %s", session_id, account_key(owner)
    )
    return new


def delete_session_write(profile: Path, session_id: str) -> bool:
    """Kasuje zapis sesji CLI wraz z katalogiem zapisów podagentów obok; ``True``, gdy był."""
    file = find_session_file(profile, session_id)
    if file is None:
        return False
    shutil.rmtree(file.with_suffix(""), ignore_errors=True)
    file.unlink(missing_ok=True)
    return True

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
