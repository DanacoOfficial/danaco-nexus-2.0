# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/agent-domain/src/nexus_agent/sandbox/sandbox_environment.py
# Responsibility:   Implements sandbox_environment.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl

"""Środowisko procesów w piaskownicy: zmienne systemu, pamięć budów, ustawienia Gradle i Bazel."""

from __future__ import annotations

import os
import re
import shutil
import time
from pathlib import Path

from nexus_agent.sandbox import bwrap_constants
from nexus_agent.sandbox.bwrap_constants import (
    ALLOWED_ENV_VARS,
    BUILD_DEPENDENCIES,
    BUILD_MEMORY,
    LIBRARY_MEMORY,
    MAVEN_TAIL,
    SIZE_MARKER,
    TO_WRITE,
)


def base_environment(extra: dict[str, str] | None = None, *, home: str = "") -> dict[str, str]:
    """Środowisko procesu w piaskownicy: wykaz dozwolonych zmiennych plus to, co podano.

    Buduje od zera, a nie odejmuje od ``os.environ`` — wykaz odejmowany trzeba by
    uzupełniać przy każdej nowej zmiennej, a zapomnienie kończy się wyciekiem.
    """
    clean = {name: os.environ[name] for name in ALLOWED_ENV_VARS if name in os.environ}
    clean.setdefault("PATH", "/danaco-nexus/danaco-programs/bin:/usr/local/bin:/usr/bin:/bin")
    if home:
        clean["HOME"] = home
        clean["TMPDIR"] = home
    return {**clean, **(extra or {})}


def system_environment() -> dict[str, str]:
    """Zmienne z ``/etc/environment`` bez niczego, co wygląda na sekret."""
    variables: dict[str, str] = {}
    try:
        rows = bwrap_constants.SYSTEM_ENVIRONMENT.read_text(encoding="utf-8").splitlines()
    except OSError:
        return variables
    for row in rows:
        name, char, value = row.strip().removeprefix("export ").partition("=")
        name = name.strip()
        if not char or not re.fullmatch(r"[A-Z_][A-Z0-9_]*", name):
            continue
        if re.search(r"TOKEN|KEY|SECRET|PASS", name):
            continue
        variables[name] = value.strip().strip("\"'")
    return variables


def program_environment(home: Path, *, memory: Path | None = None) -> dict[str, str]:
    """Funkcja zwraca zmienne ``/etc/environment`` dla programów w piaskownicy, z zapisem poza
    łańcuchem narzędzi.

    ``dom`` to katalog domowy uruchomienia (zapisywalny w piaskownicy); ``pamiec`` — trwała
    pamięć zależności budów konta (Gradle, pnpm, npm, Maven), także zapisywalna. Bez niej
    zależności lądują w ``dom``. ``PATH`` zostaje z ``/etc/environment``; wywołujący, który
    składa własną ścieżkę programów, nadpisuje ją.
    """
    variables = system_environment()
    for name, subdirectory in TO_WRITE.items():
        if name in variables:
            variables[name] = str(home / subdirectory)
    database = memory or home / ".cache" / "budowy"
    for name, subdirectory in BUILD_DEPENDENCIES.items():
        variables[name] = str(database / subdirectory)
    variables["MAVEN_OPTS"] = (
        f"-Dmaven.repo.local={database / 'maven'} -Dmaven.repo.local.tail={MAVEN_TAIL}"
    )
    for name, subdirectory in LIBRARY_MEMORY.items():
        variables[name] = str(home / subdirectory)
    return variables


def build_memory_directory(nexus_memory: Path, account: object) -> Path:
    """Funkcja zwraca katalog trwałej pamięci budów konta (bez zakładania)."""
    return nexus_memory / BUILD_MEMORY / str(account)


def build_memory(nexus_memory: Path, account: object) -> Path:
    """Trwała pamięć zależności budów konta: zakłada ją (``0700``) i pilnuje limitu rozmiaru.

    Rozmiar liczony bez wchodzenia w dowiązania (program w piaskownicy mógł je założyć); po
    przekroczeniu ``PAMIEC_BUDOW_LIMIT_B`` pamięć znika w całości — następna budowa pobiera
    zależności od nowa.
    """
    directory = build_memory_directory(nexus_memory, account)
    marker = directory / SIZE_MARKER
    try:
        if time.time() - marker.stat().st_mtime < bwrap_constants.BUILD_MEMORY_CHECK_S:
            return directory
    except OSError:
        pass
    if directory.is_dir() and _size(directory) > bwrap_constants.BUILD_MEMORY_LIMIT_B:
        shutil.rmtree(directory, ignore_errors=True)
    directory.mkdir(mode=0o700, parents=True, exist_ok=True)
    marker.touch()
    return directory


def _size(directory: Path) -> int:
    """Funkcja zwraca sumę rozmiarów plików w drzewie, bez wchodzenia w dowiązania."""
    together = 0
    for path, _directories, files in os.walk(directory):
        for name in files:
            try:
                together += os.lstat(os.path.join(path, name)).st_size
            except OSError:
                continue
    return together


def gradle_settings(directory: Path) -> None:
    """Funkcja zapisuje ``gradle.properties`` z przekaźnikiem sieci w ``GRADLE_USER_HOME`` (wrapper
    i demon Gradle).

    Zakłada plik tylko wtedy, gdy go nie ma — zmiany użytkownika zostają. Katalog bywa trwały
    i zapisywalny z piaskownicy (pamięć budów konta), więc zapis idzie przez deskryptory
    z ``O_NOFOLLOW``: podłożone dowiązanie nie skieruje go poza katalog. Rodzic katalogu
    (pamięć konta albo katalog domowy zadania) zakłada serwer.
    """
    from nexus_agent.sandbox.network_proxy import JAVA_PROPERTIES

    directory.parent.mkdir(parents=True, exist_ok=True)
    parent = os.open(directory.parent, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        try:
            os.mkdir(directory.name, 0o700, dir_fd=parent)
        except FileExistsError:
            pass
        try:
            gradle = os.open(
                directory.name, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=parent
            )
        except OSError:
            return  # Dowiązanie albo plik w miejscu katalogu — nic nie zapisujemy.
        try:
            flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW
            file = os.open("gradle.properties", flags, 0o644, dir_fd=gradle)
        except OSError:
            return
        finally:
            os.close(gradle)
    finally:
        os.close(parent)
    with os.fdopen(file, "w", encoding="utf-8") as stream:
        stream.write("# Przekaźnik sieci piaskownicy Nexusa (wrapper i demon Gradle).\n")
        stream.writelines(f"systemProp.{name}={value}\n" for name, value in JAVA_PROPERTIES.items())


def bazelrc(memory: Path | None) -> str:
    """Funkcja zwraca treść ``~/.bazelrc`` uruchomienia: katalog wyjściowy Bazela leży poza
    projektem.

    Domyślny (``~/.cache/bazel``) leży w katalogu domowym uruchomienia, a ten — wewnątrz katalogu
    roboczego albo projektu, i Bazel odmawia budowy („The repo contents cache … is inside the main
    repo”). Katalog wyjściowy leży w pamięci budów konta, a bez niej w ``/tmp`` piaskownicy.
    """
    root = memory / "bazel" if memory else "/tmp/bazel"
    return f"startup --output_user_root={root}\n"

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
