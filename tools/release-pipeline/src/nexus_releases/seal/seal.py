# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           tools/release-pipeline/src/nexus_releases/seal/seal.py
# Responsibility:   Implements seal.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Nakładka utwardzająca `nexus-releases-seal`: utwardza wersję rejestru wydań po przyjęciu.

Uruchamia ją administrator środowiska (uprawnienia wyższe niż konto potoku) dla konta wskazanego
zmienną
`DANACO_NEXUS_2_RELEASES_PIPELINE_ACCOUNT`; katalog rejestru wskazuje `DANACO_NEXUS_2_RELEASES_DIR`.
Plik jest samodzielny
(tylko biblioteka standardowa), więc można go zainstalować poza repozytorium, które nie jest zaufane
dla uprzywilejowanego konta. Jedna operacja: katalog `<wersja>.tmp` składnika
(albo wersji ekosystemu) dostaje dowiązania twarde do niezmienionych plików poprzedniej wersji,
właściciela `root:root`, odebrane prawo zapisu i nazwę `<wersja>` (`rename(2)`).

Argumenty są walidowane wzorcem, a drzewo przesyłki, do którego zapisuje konto potoku,
przechodzi się bez podążania za dowiązaniami i z blokowaniem katalogów przed zapisem
(chown i chmod na deskryptorze katalogu przed obsługą jego wpisów), żeby konto potoku nie mogło
podmienić wpisu w trakcie utwardzania.
"""

from __future__ import annotations

import hashlib
import os
import pwd
import re
import stat
import sys
from pathlib import Path

RELEASES = Path(os.environ.get("DANACO_NEXUS_2_RELEASES_DIR", ""))
PIPELINE_ACCOUNT = os.environ.get("DANACO_NEXUS_2_RELEASES_PIPELINE_ACCOUNT", "")
COMPONENT = re.compile(r"[a-z][a-z0-9-]*")
VERSION = re.compile(r"[0-9]{8}-[0-9]{6}-[0-9a-f]{8}")
WRITE_BITS = stat.S_IWUSR | stat.S_IWGRP | stat.S_IWOTH
EXECUTE_BITS = stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH
BLOCK = 1024 * 1024
FILES_DIRECTORY = "files"


class SealError(Exception):
    """Odmowa utwardzenia; komunikat trafia na stderr, kod wyjścia 1."""


def _digest(descriptor: int) -> str:
    sha = hashlib.sha256()
    while block := os.read(descriptor, BLOCK):
        sha.update(block)
    return sha.hexdigest()


def _open_regular(name: str, dir_fd: int) -> int:
    return os.open(name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=dir_fd)


def _previous_files(versions: Path, version: str) -> Path | None:
    """Katalog `files` najnowszej wcześniejszej wersji; `None`, gdy to pierwsza wersja."""
    earlier = sorted(
        entry.name
        for entry in versions.iterdir()
        if VERSION.fullmatch(entry.name) and entry.name < version and entry.is_dir()
    )
    for name in reversed(earlier):
        files = versions / name / FILES_DIRECTORY
        if files.is_dir():
            return files
    return None


def _same_content(candidate: Path, descriptor: int, size: int) -> bool:
    try:
        info = candidate.lstat()
    except FileNotFoundError:
        return False
    if not stat.S_ISREG(info.st_mode) or info.st_size != size:
        return False
    other = os.open(candidate, os.O_RDONLY | os.O_NOFOLLOW)
    try:
        return _digest(other) == _digest(descriptor)
    finally:
        os.close(other)


def _link_unchanged(name: str, dir_fd: int, previous: Path) -> None:
    """Zastępuje plik dowiązaniem twardym do pliku poprzedniej wersji o tej samej treści i
    trybie."""
    if not stat.S_ISREG(os.stat(name, dir_fd=dir_fd, follow_symlinks=False).st_mode):
        return
    descriptor = _open_regular(name, dir_fd)
    try:
        info = os.fstat(descriptor)
        if not _same_content(previous, descriptor, info.st_size):
            return
        if previous.lstat().st_mode & EXECUTE_BITS != info.st_mode & EXECUTE_BITS:
            return
    finally:
        os.close(descriptor)
    temporary = f".{name}.link"
    os.link(previous, temporary, dst_dir_fd=dir_fd, follow_symlinks=False)
    os.replace(temporary, name, src_dir_fd=dir_fd, dst_dir_fd=dir_fd)


def _lock_entry(name: str, dir_fd: int, owner: tuple[int, int] | None) -> None:
    info = os.stat(name, dir_fd=dir_fd, follow_symlinks=False)
    if stat.S_ISLNK(info.st_mode):
        if owner is not None:
            os.chown(name, *owner, dir_fd=dir_fd, follow_symlinks=False)
        return
    if owner is not None:
        os.chown(name, *owner, dir_fd=dir_fd, follow_symlinks=False)
    os.chmod(name, stat.S_IMODE(info.st_mode) & ~WRITE_BITS, dir_fd=dir_fd)


def _take_directory(dir_fd: int, owner: tuple[int, int] | None) -> None:
    """Zmienia właściciela i odbiera zapis grupie i innym; zapis roota zostaje do końca
    przejścia."""
    if owner is not None:
        os.fchown(dir_fd, *owner)
    os.fchmod(dir_fd, stat.S_IMODE(os.fstat(dir_fd).st_mode) & ~(stat.S_IWGRP | stat.S_IWOTH))


def _lock_directory(dir_fd: int) -> None:
    os.fchmod(dir_fd, stat.S_IMODE(os.fstat(dir_fd).st_mode) & ~WRITE_BITS)


def harden(top: Path, previous: Path | None, *, owner: tuple[int, int] | None) -> None:
    """Funkcja wykonuje dwa przejścia: z góry na dół (blokada katalogu, potem wpisy), z dołu do góry
    (zapis off)."""
    for directory, _, files, dir_fd in os.fwalk(top, topdown=True, follow_symlinks=False):
        relative = Path(directory).relative_to(top)
        _take_directory(dir_fd, owner)
        for name in files:
            if previous is not None and relative.parts[:1] == (FILES_DIRECTORY,):
                _link_unchanged(
                    name, dir_fd, previous / relative.relative_to(FILES_DIRECTORY) / name
                )
            _lock_entry(name, dir_fd, owner)
    for _, _, _, dir_fd in os.fwalk(top, topdown=False, follow_symlinks=False):
        _lock_directory(dir_fd)


def seal(
    releases: Path,
    component: str | None,
    version: str,
    *,
    owner: tuple[int, int] | None = (0, 0),
    expected_uid: int | None = None,
) -> Path:
    """Utwardza `<wersja>.tmp` składnika (`component`) albo wersji ekosystemu (`None`)."""
    if (component is not None and not COMPONENT.fullmatch(component)) or not VERSION.fullmatch(
        version
    ):
        raise SealError("Niepoprawny identyfikator składnika albo wersja.")
    versions = releases / "apps" / component / "versions" if component else releases / "ecosystem"
    temporary, final = versions / f"{version}.tmp", versions / version
    info = temporary.lstat() if temporary.exists() or temporary.is_symlink() else None
    if info is None or not stat.S_ISDIR(info.st_mode):
        raise SealError(f"Brak katalogu {temporary.name} (musi być zwykłym katalogiem).")
    if expected_uid is not None and info.st_uid != expected_uid:
        raise SealError(f"{temporary.name} nie należy do konta potoku.")
    if final.exists():
        raise SealError(f"Wersja {version} już istnieje; wersje są niezmienne.")
    previous = _previous_files(versions, version) if component else None
    harden(temporary, previous, owner=owner)
    os.rename(temporary, final)
    return final


def prepare(releases: Path, component: str, *, owner: tuple[int, int] | None) -> Path:
    """Zakłada `apps/<składnik>/{versions,channels}` dla konta potoku (`apps/` należy do roota).

    `versions` ma bit lepki: konto potoku zapisuje w nim `<wersja>.tmp`, ale nie przemianuje
    ani nie usunie utwardzonej wersji należącej do roota.
    """
    if not COMPONENT.fullmatch(component):
        raise SealError("Niepoprawny identyfikator składnika.")
    base = releases / "apps" / component
    for name, mode in (("versions", 0o1755), ("channels", 0o755)):
        directory = base / name
        directory.mkdir(parents=True, exist_ok=True)
        if owner is not None:
            os.chown(directory, *owner)
        directory.chmod(mode)
    return base


def _usage_error() -> SealError:
    return SealError(
        "Użycie: nexus-releases-seal <składnik> <wersja> | --ecosystem <wersja> | "
        "--prepare <składnik>"
    )


def main(argv: list[str]) -> int:
    if os.geteuid() != 0:
        print("Nakładka działa wyłącznie jako root (sudo -n).", file=sys.stderr)
        return 1
    try:
        if len(argv) == 2 and argv[0] == "--ecosystem":
            component, version = None, argv[1]
        elif len(argv) == 2:
            component, version = argv
        else:
            raise SealError(
                "Użycie: nexus-releases-seal <składnik> <wersja> | --ecosystem <wersja>"
            )
        uid = pwd.getpwnam(PIPELINE_ACCOUNT).pw_uid
        print(seal(RELEASES, component, version, expected_uid=uid))
    except (SealError, KeyError, OSError) as error:
        print(f"nexus-releases-seal: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
