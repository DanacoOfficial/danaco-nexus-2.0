# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/agent-domain/src/nexus_agent/sandbox/bwrap_runtime.py
# Responsibility:   Implements bwrap_runtime.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl

"""Wykrywanie bubblewrap i składanie /etc oraz katalogów zapisu piaskownicy."""

from __future__ import annotations

import functools
import grp
import logging
import os
import pwd
import shutil
import subprocess
import tempfile
import threading
from pathlib import Path

from nexus_agent.sandbox.bwrap_constants import (
    ALLOWED_ETC_PATHS,
    ETC,
    HOST_NAME,
    SYSTEM_LINKS,
)

logger = logging.getLogger(__name__)


def find_bwrap() -> str:
    """Ścieżka do ``bwrap`` albo pusty napis, gdy program nie jest zainstalowany."""
    return shutil.which("bwrap") or ""


@functools.cache
def available() -> bool:
    """Czy piaskownica działa na tym systemie (``bwrap`` uruchamia proces testowy)."""
    program = find_bwrap()
    if not program:
        return False
    try:
        # Bez ``--share-net``, jak domyślna piaskownica: sprawdzenie obejmuje własną przestrzeń
        # sieciową.
        check = [program, "--unshare-all", "--ro-bind", "/usr", "/usr"]
        for target, symlink in SYSTEM_LINKS:
            if Path(symlink).is_symlink():
                check += ["--symlink", target, symlink]
        result = subprocess.run(
            [*check, "--", "/usr/bin/true"],
            capture_output=True,
            timeout=20,
            check=False,
        )
    except (OSError, subprocess.SubprocessError):
        return False
    if result.returncode != 0:
        logger.warning(
            "bwrap nie działa na tym systemie: %s", result.stderr.decode("utf-8", "replace")[:200]
        )
    return result.returncode == 0


def _write_directories(write: tuple[Path, ...]) -> list[Path]:
    """Funkcja zwraca katalogi do zapisu bez powtórzeń i bez ścieżek zawartych w innych."""
    unique: list[Path] = []
    for directory in sorted({path.resolve() for path in write if path}, key=lambda p: len(p.parts)):
        if any(directory.is_relative_to(above) for above in unique):
            continue
        unique.append(directory)
    return unique


def _etc_content() -> dict[str, str]:
    """Funkcja zwraca ``passwd``, ``group`` i ``hosts`` piaskownicy: tylko bieżące konto, bez kont i
    nazw serwera.

    Katalog domowy w ``passwd`` to ``/tmp`` — Java bierze ``user.home`` z ``getpwuid``, a nie
    z ``HOME``, a ``/tmp`` w piaskownicy jest zapisywalny.
    """
    uid, gid = os.getuid(), os.getgid()
    try:
        account = pwd.getpwuid(uid).pw_name
    except KeyError:
        account = "agent"
    try:
        group_name = grp.getgrgid(gid).gr_name
    except KeyError:
        group_name = account
    passwd = ["root:x:0:0:root:/root:/usr/sbin/nologin"]
    if uid not in (0, 65534):
        passwd.append(f"{account}:x:{uid}:{gid}::/tmp:/bin/bash")
    passwd.append("nobody:x:65534:65534:nobody:/nonexistent:/usr/sbin/nologin")
    group = ["root:x:0:"]
    if gid not in (0, 65534):
        group.append(f"{group_name}:x:{gid}:")
    group.append("nogroup:x:65534:")
    hosts = f"127.0.0.1\tlocalhost {HOST_NAME}\n::1\tlocalhost ip6-localhost ip6-loopback\n"
    return {"passwd": "\n".join(passwd) + "\n", "group": "\n".join(group) + "\n", "hosts": hosts}


_etc_directory: Path | None = None


_etc_lock = threading.Lock()


def etc_directory() -> Path:
    """Funkcja zwraca katalog z plikami ``/etc`` generowanymi dla piaskownicy, zakładany raz na
    proces.

    Znika po sprzątaniu katalogu tymczasowego, a proces roboczy żyje tygodniami — wtedy
    powstaje od nowa, zamiast psuć każde uruchomienie błędem ``bwrap`` o braku źródła.
    """
    global _etc_directory
    with _etc_lock:
        contents = _etc_content()
        directory = _etc_directory
        if directory is None or any(
            not (directory / name).is_file()
            or (directory / name).read_text(encoding="utf-8") != content
            for name, content in contents.items()
        ):
            directory = Path(tempfile.mkdtemp(prefix="nexus-etc-"))
            for name, content in contents.items():
                (directory / name).write_text(content, encoding="utf-8")
            _etc_directory = directory
        return directory


def _etc_mounting() -> list[str]:
    """Funkcja zwraca argumenty ``bwrap`` składające ``/etc`` z wykazu dozwolonych i plików
    generowanych."""
    args = ["--dir", str(ETC)]
    for entry in ALLOWED_ETC_PATHS:
        path = ETC / entry
        if path.is_symlink():
            # Dowiązanie zostaje dowiązaniem (``resolv.conf`` prowadzi do ``/run/systemd/resolve``).
            args += ["--symlink", os.readlink(path), str(path)]
        elif path.exists():
            args += ["--ro-bind", str(path), str(path)]
    generowane = etc_directory()
    for name in _etc_content():
        args += ["--ro-bind", str(generowane / name), str(ETC / name)]
    return args

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
