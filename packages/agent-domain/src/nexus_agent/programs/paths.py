# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/agent-domain/src/nexus_agent/programs/paths.py
# Responsibility:   Implements paths.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl

"""Ścieżki programów serwera.

Programy leżą w katalogu programów serwera według dziedzin (``servers/tika``, ``code/node``,
``assets/web``…), a usługi, na których działa sam Nexus (PostgreSQL, Valkey, Qdrant, FrankenPHP,
LanguageTool), poza katalogiem programów — w ``/danaco/uslugi/<usługa>``. Kod pyta o pozycję
i dostaje jej katalog. Katalogi ``bin/``, ``models/`` i ``catalog/`` leżą wprost
w katalogu programów serwera, więc ich tu nie ma.

Moduł korzysta tylko z biblioteki standardowej — wczytują go też skrypty spoza pakietu
``nexus`` (``frontend/scripts``) i testy plików wartości jednostek systemd.
"""

from __future__ import annotations

import os
from pathlib import Path

#: Stała wskazuje wspólny katalog programów serwera.
PROGRAMS = Path("/danaco-nexus/danaco-programs")
#: Stała wskazuje usługi infrastruktury Nexusa — leżą poza katalogiem programów i są niewidoczne dla
#: agenta.
SERVICES = Path("/danaco/uslugi")

#: Pozycja to katalog względem ``PROGRAMY`` albo bezwzględnie w ``USLUGI``. ``java`` to JDK agenta
#: i narzędzi (Tika), ``java-uslugi`` — własny JDK usług Nexusa (LanguageTool).
LAYOUT: dict[str, str] = {
    "postgresql": "/danaco/uslugi/postgresql",
    "frankenphp": "/danaco/uslugi/frankenphp",
    "valkey": "/danaco/uslugi/valkey",
    "qdrant": "/danaco/uslugi/qdrant",
    "languagetool": "/danaco/uslugi/languagetool",
    "tika": "servers/tika",
    "node": "code/node",
    "java": "code/java/jdk-21",
    "java-uslugi": "/danaco/uslugi/java/jdk-21",
    "jdk-21": "code/java/jdk-21",
    "android-sdk": "code/android/sdk",
    "flutter": "code/flutter",
    "uv-pythony": "code/python/interpretery",
    "ffmpeg": "video/ffmpeg-9/program/bin",
    "realesrgan": "images/realesrgan/program",
    "playwright": "web/playwright",
    "mowa": "audio/mowa/srodowisko",
    "web": "assets/web",
    "web-biblioteki": "assets/web-biblioteki",
    "kroje": "assets/kroje",
    "grafika": "assets/grafika",
    "ruch": "assets/motion",
    "media": "assets/media",
    "zasoby-3d": "assets/3d",
}


def program_directory(
    position: str, root: Path | None = None, services: Path | None = None
) -> Path:
    """Funkcja zwraca katalog pozycji, bez zaglądania na dysk.

    ``korzen`` zastępuje ``PROGRAMY``, a ``uslugi`` — ``USLUGI`` (testy na katalogu tymczasowym).
    """
    path = LAYOUT[position]
    if path.startswith("/"):
        return (services or SERVICES) / Path(path).relative_to(SERVICES)
    return (root or PROGRAMS) / path


def program_path(
    position: str,
    *parts: str,
    override: str | os.PathLike[str] | None = None,
    root: Path | None = None,
    services: Path | None = None,
) -> Path:
    """Funkcja zwraca ścieżkę w katalogu pozycji (``czesci`` względem niego).

    ``nadpisanie`` — wartość ustawienia albo zmiennej środowiska; niepusta wygrywa z katalogiem
    pozycji.
    """
    if override:
        return Path(override)
    return program_directory(position, root, services).joinpath(*parts)

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
