# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/agent-domain/src/nexus_agent/engine/accounts.py
# Responsibility:   Implements accounts.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl

"""Konta Claude, na których pracuje CLI, i przełączanie między nimi.

Tokeny OAuth kont leżą w profilu CLI, po jednym w pliku: ``<profil>/oauth-tokens/<nazwa>``
(na przykład ``konto-1``, ``konto-2``). Kolejność kont to kolejność nazw (``konto-2`` przed
``konto-10``). Profil bez katalogu kont pracuje na jednym tokenie ``<profil>/oauth-token``,
jak dotąd.

Konto, które zgłosiło limit użycia albo błąd logowania, odpoczywa: przez ``PRZERWA_LIMIT_S``
(albo do chwili odnowienia limitu, gdy CLI ją podał) i ``PRZERWA_LOGOWANIE_S``. Wybór
bierze pierwsze konto bez przerwy; gdy odpoczywają wszystkie — to, które wróci najwcześniej.
Stan przerw żyje w procesie roboczym: po restarcie konto zostaje sprawdzone od nowa,
a pierwszy błąd znów je odsunie.

Sesje CLI (``projects/``) leżą w profilu, nie przy koncie, więc przebieg przeniesiony na
inne konto wznawia tę samą sesję z pełnym kontekstem.
"""

from __future__ import annotations

import re
import threading
import time
from dataclasses import dataclass
from pathlib import Path

ACCOUNTS_DIR = "oauth-tokens"
TOKEN_FILE = "oauth-token"
TOKEN_PATTERN = re.compile(r"sk" + r"-ant-oat01-[A-Za-z0-9_-]{60,}")
PAUSE_LIMIT_S = 30 * 60
LOGIN_PAUSE_S = 6 * 60 * 60
#: Funkcja zwraca najdłuższą przerwę po limicie z podaną chwilą odnowienia (limit tygodniowy).
PAUSE_LIMIT_MAX_S = 7 * 24 * 60 * 60

LIMIT_PATTERNS = (
    "session limit",
    "usage limit",
    "weekly limit",
    "rate limit",
    '"api_error_status":429',
)
AUTH_PATTERNS = (
    "could not be refreshed",
    "failed to authenticate",
    "invalid api key",
    "not logged in",
    "/login",
)

LIMIT = "limit"
LOGIN = "logowanie"


@dataclass(frozen=True)
class Account:
    """Klasa opisuje jedno konto Claude: nazwę pliku z tokenem i sam token."""

    name: str
    token: str


_lock = threading.Lock()
#: (profil, nazwa konta) — chwila (``time.time()``), do której konto odpoczywa.
_pauses: dict[tuple[str, str], float] = {}


def _sorting_key(name: str) -> list[int | str]:
    return [int(part) if part.isdigit() else part for part in re.split(r"(\d+)", name)]


def _read(file: Path) -> str:
    try:
        return "".join(file.read_text(encoding="utf-8").split())
    except OSError:
        return ""


def accounts(profile: Path) -> list[Account]:
    """Funkcja zwraca konta profilu w kolejności użycia (puste pliki pomija)."""
    directory = profile / ACCOUNTS_DIR
    result: list[Account] = []
    try:
        files = sorted(
            (p for p in directory.iterdir() if p.is_file() and not p.name.startswith(".")),
            key=lambda p: _sorting_key(p.name),
        )
    except OSError:
        files = []
    for file in files:
        token = _read(file)
        if token:
            result.append(Account(file.name, token))
    if result:
        return result
    token = _read(profile / TOKEN_FILE)
    return [Account(TOKEN_FILE, token)] if token else []


def _key(profile: Path, name: str) -> tuple[str, str]:
    return (str(profile.resolve()), name)


def pause_until(profile: Path, name: str) -> float:
    """Chwila końca przerwy konta (0, gdy konto jest dostępne)."""
    with _lock:
        end = _pauses.get(_key(profile, name), 0.0)
    return end if end > time.time() else 0.0


def choose(
    profile: Path, skip: set[str] | frozenset[str] = frozenset(), preferred: str | None = None
) -> Account | None:
    """Konto do pracy: ``preferowane``, gdy dostępne; inaczej pierwsze bez przerwy, a gdy
    odpoczywają wszystkie — najwcześniej wracające.

    ``preferowane`` to konto, na którym rozmowa pracowała dotąd (przyklejanie: cache promptu
    jest w obrębie konta, więc przeniesienie rozmowy kosztuje pełny odczyt historii). Nie wygrywa,
    gdy odpoczywa po limicie albo błędzie logowania. ``pomin`` to konta już wypróbowane w tym
    przebiegu; ``None``, gdy nie zostało żadne.
    """
    candidates = [account for account in accounts(profile) if account.name not in skip]
    if not candidates:
        return None
    if preferred:
        chosen = next((account for account in candidates if account.name == preferred), None)
        if chosen is not None and not pause_until(profile, chosen.name):
            return chosen
    pauses = {account.name: pause_until(profile, account.name) for account in candidates}
    free = [account for account in candidates if not pauses[account.name]]
    if free:
        return free[0]
    return min(candidates, key=lambda account: pauses[account.name])


def move_away(profile: Path, name: str, kind: str, to_moment: float | None = None) -> float:
    """Daje kontu przerwę po błędzie ``rodzaj``; zwraca chwilę jej końca."""
    teraz = time.time()
    if kind == LIMIT and to_moment and teraz < to_moment <= teraz + PAUSE_LIMIT_MAX_S:
        end = to_moment
    else:
        end = teraz + (LOGIN_PAUSE_S if kind == LOGIN else PAUSE_LIMIT_S)
    with _lock:
        _pauses[_key(profile, name)] = max(end, _pauses.get(_key(profile, name), 0.0))
    return end


def clear_pauses() -> None:
    """Zapomina wszystkie przerwy (testy)."""
    with _lock:
        _pauses.clear()


def error_kind(text: str) -> str | None:
    """``LIMIT`` albo ``LOGOWANIE``, gdy błąd dotyczy konta, a nie zadania; inaczej ``None``."""
    small = text.lower()
    if any(pattern in small for pattern in LIMIT_PATTERNS):
        return LIMIT
    if any(pattern in small for pattern in AUTH_PATTERNS):
        return LOGIN
    return None

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
