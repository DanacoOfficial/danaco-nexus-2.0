# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/agent-domain/src/nexus_agent/sandbox/bwrap_secrets.py
# Responsibility:   Implements bwrap_secrets.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl

"""Zasłanianie sekretów w łańcuchu narzędzi: wyszukiwanie plików z sekretami i ich
pusty zamiennik."""

from __future__ import annotations

import asyncio
import logging
import os
import threading
import time
from pathlib import Path

from nexus_agent.sandbox import bwrap_constants
from nexus_agent.sandbox.bwrap_constants import (
    LOGIN_NPMRC,
    SECRET_NAMES,
    SECRET_VARIABLE,
    SECRETS_DEPTH,
    SECRETS_ENV_EXCEPTIONS,
    SECRETS_PATTERNS,
    SECRETS_SKIPPED,
    SECRETS_SKIPPED_ROOT,
)
from nexus_agent.sandbox.bwrap_runtime import available, etc_directory

logger = logging.getLogger(__name__)


def _npmrc_with_login(path: Path) -> bool:
    try:
        content = path.read_bytes()[:65_536].decode("utf-8", "replace")
    except OSError:
        # Plik, którego konto usługi nie przeczyta, i tak jest dla agenta pusty.
        return True
    return bool(LOGIN_NPMRC.search(content))


def _secret_after_name(name: str) -> bool | None:
    """Rozstrzygnięcie po samej nazwie pliku; ``None`` — o ``.npmrc`` rozstrzyga treść."""
    name = name.lower()
    if name in SECRET_NAMES:
        return True
    if name.endswith(SECRETS_PATTERNS):
        return False
    if (name.endswith(".env") and name not in SECRETS_ENV_EXCEPTIONS) or name.startswith(".env."):
        return True
    return None if name == ".npmrc" else False


def secret_file(path: Path) -> bool:
    """Czy plik łańcucha narzędzi jest sekretem do zasłonięcia (wzorce wyżej)."""
    after_name = _secret_after_name(path.name)
    return _npmrc_with_login(path) if after_name is None else after_name


def _search_secret(root: Path) -> tuple[Path, ...]:
    """Funkcja zwraca zwykłe pliki z sekretami w łańcuchu (bez dowiązań), z limitem głębokości.

    Nazwę sprawdza przed wywołaniami systemowymi: kandydatów jest kilkadziesiąt na ponad sto tysięcy
    plików, a ``stat`` każdego pliku na zimnej pamięci dysku był głównym kosztem przeszukania.
    """
    start = time.monotonic()
    found: list[Path] = []
    for directory, subdirectories, files in os.walk(root):
        slot = Path(directory)
        depth = len(slot.relative_to(root).parts)
        skipped = SECRETS_SKIPPED | SECRETS_SKIPPED_ROOT if depth == 0 else SECRETS_SKIPPED
        subdirectories[:] = (
            [] if depth >= SECRETS_DEPTH else [n for n in subdirectories if n not in skipped]
        )
        for name in files:
            if _secret_after_name(name) is False:
                continue
            path = slot / name
            try:
                if not path.is_symlink() and path.is_file() and secret_file(path):
                    found.append(path)
            except OSError:
                # Pliku, którego konto usługi nie sprawdzi (katalog bez prawa przejścia), nie
                # przeczyta
                # ono też w piaskownicy — jeden taki plik nie może wywrócić całego przeszukania.
                continue
    logger.info(
        "Piaskownica: %d plików z sekretami w %s zasłoniętych (przeszukanie %.1f s).",
        len(found),
        root,
        time.monotonic() - start,
    )
    return tuple(sorted(found))


_secrets: dict[Path, tuple[float, tuple[Path, ...]]] = {}


_refreshed_secrets: set[Path] = set()


_secret_lock = threading.Lock()


#: Pierwsze przeszukanie łańcucha idzie raz: równoległe wywołania czekają na jego wynik.
_first_search = threading.Lock()


def _refresh_secrets(root: Path) -> tuple[Path, ...]:
    """Funkcja przeszukuje łańcuch i zapisuje listę. Błąd przeszukania nie zapisuje niczego (dawniej
    pusta lista na
    ``SEKRETY_WAZNOSC_S`` — piaskownica bez zasłon): pierwsze wywołanie zgłasza go dalej, więc
    polecenie piaskownicy nie powstaje, a odświeżenie w tle zostawia poprzednią, pełną listę."""
    try:
        list_ = _search_secret(root)
    except BaseException:
        with _secret_lock:
            _refreshed_secrets.discard(root)
        logger.exception(
            "Piaskownica: nie udało się przeszukać %s — lista sekretów bez zmian.", root
        )
        raise
    with _secret_lock:
        _secrets[root] = (time.monotonic(), list_)
        _refreshed_secrets.discard(root)
    return list_


def secret_files(root: Path | None = None) -> tuple[Path, ...]:
    """Funkcja zwraca pliki z sekretami w łańcuchu narzędzi do zasłonięcia w piaskownicy.

    Pierwsze wywołanie w procesie przeszukuje łańcuch (pomiar: ok. 0,3 s na ciepłej pamięci dysku);
    równoległe pierwsze wywołania czekają na to jedno przeszukanie. Kod asynchroniczny przygotowuje
    listę przez ``przygotuj_sekrety`` (w wątku), a procesy rozgrzewają ją przy starcie
    (``przygotuj``). Potem lista żyje ``SEKRETY_WAZNOSC_S`` i odświeża się w tle, a do tego czasu
    obowiązuje poprzednia — uruchomienie programu nie czeka na przeszukiwanie. Plik usunięty
    w międzyczasie wypada z listy (``polecenie`` zasłania wyłącznie istniejące).
    """
    root = root or bwrap_constants.TOOLCHAIN
    with _secret_lock:
        passed = os.environ.get(SECRET_VARIABLE)
        if root == bwrap_constants.TOOLCHAIN and root not in _secrets and passed is not None:
            _secrets[root] = (
                time.monotonic(),
                tuple(Path(path) for path in passed.split(os.pathsep) if path),
            )
        write = _secrets.get(root)
        fresh = (
            write is not None and time.monotonic() - write[0] < bwrap_constants.SECRETS_VALIDITY_S
        )
        in_background = write is not None and not fresh and root not in _refreshed_secrets
        if in_background:
            _refreshed_secrets.add(root)
    if write is None:
        with _first_search:
            with _secret_lock:
                write = _secrets.get(root)
            if write is None:
                return _refresh_secrets(root)
        return write[1]
    if in_background:
        watek = threading.Thread(
            target=_refresh_secrets, args=(root,), name="sekrety-piaskownicy", daemon=True
        )
        watek.start()
    return write[1]


def secrets_for_mcp_process() -> dict[str, str]:
    """Zmienna z listą sekretów łańcucha dla serwera MCP — tylko gdy lista jest pełna i świeża."""
    with _secret_lock:
        write = _secrets.get(bwrap_constants.TOOLCHAIN)
    if write is None or time.monotonic() - write[0] >= bwrap_constants.SECRETS_VALIDITY_S:
        return {}
    return {SECRET_VARIABLE: os.pathsep.join(str(path) for path in write[1])}


def forget_secrets() -> None:
    """Czyści zapamiętaną listę (następne wywołanie przeszuka łańcuch od nowa)."""
    with _secret_lock:
        _secrets.clear()
        _refreshed_secrets.clear()


def enabled_masking() -> bool:
    """Funkcja czyta przełącznik ``DANACO_NEXUS_2_SANDBOX_MASK_SECRETS`` (domyślnie włączony)."""
    from nexus_agent.config import get_settings

    return get_settings().sandbox_mask_secrets


def prepare() -> None:
    """Funkcja rozgrzewa proces przy starcie (w wątku): sprawdza ``bwrap`` i listę sekretów
    łańcucha.

    Oba kroki są leniwe i synchroniczne — bez rozgrzewki pierwsze polecenie piaskownicy po starcie
    API albo workera wykonałoby je w pętli zdarzeń i zatrzymało wszystkie żądania procesu.
    """
    if not available():
        return
    if bwrap_constants.TOOLCHAIN.is_dir() and enabled_masking():
        secret_files(bwrap_constants.TOOLCHAIN)


async def prepare_secrets() -> None:
    """Lista sekretów gotowa, zanim kod asynchroniczny zbuduje polecenie piaskownicy.

    Pierwsze przeszukanie idzie w wątku; gotowa lista (także przeterminowana, którą odświeża wątek
    w tle) nie kosztuje skoku do wątku.
    """
    if not (bwrap_constants.TOOLCHAIN.is_dir() and enabled_masking()):
        return
    with _secret_lock:
        ready = bwrap_constants.TOOLCHAIN in _secrets
    if not ready:
        await asyncio.to_thread(secret_files, bwrap_constants.TOOLCHAIN)


def empty_file() -> Path:
    """Pusty plik tylko do odczytu, którym piaskownica zasłania pliki z sekretami."""
    file = etc_directory() / "pusty"
    if not file.is_file() or file.stat().st_size:
        file.unlink(missing_ok=True)
        file.write_bytes(b"")
        file.chmod(0o444)
    return file

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
