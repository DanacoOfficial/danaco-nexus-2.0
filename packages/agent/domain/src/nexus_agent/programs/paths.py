"""Ścieżki programów serwera ns341156.

Programy leżą w ``/danaco/programy`` według dziedzin (``serwery/tika``, ``kod/node``,
``zasoby/web``…), a usługi, na których działa sam Nexus (PostgreSQL, Valkey, Qdrant, FrankenPHP,
LanguageTool), poza katalogiem programów — w ``/danaco/uslugi/<usługa>``. Kod pyta o pozycję
i dostaje jej katalog. Katalogi ``bin/``, ``modele/`` i ``katalog/`` leżą wprost
w ``/danaco/programy``, więc ich tu nie ma.

Moduł korzysta tylko z biblioteki standardowej — wczytują go też skrypty spoza pakietu
``nexus`` (``frontend/scripts``) i testy plików wartości jednostek systemd.
"""

from __future__ import annotations

import os
from pathlib import Path

#: Wspólny katalog programów serwera.
PROGRAMY = Path("/danaco/programy")
#: Usługi infrastruktury Nexusa — poza katalogiem programów, niewidoczne dla agenta.
USLUGI = Path("/danaco/uslugi")

#: Pozycja → katalog względem ``PROGRAMY`` albo bezwzględnie w ``USLUGI``. ``java`` to JDK agenta
#: i narzędzi (Tika), ``java-uslugi`` — własny JDK usług Nexusa (LanguageTool).
UKLAD: dict[str, str] = {
    "postgresql": "/danaco/uslugi/postgresql",
    "frankenphp": "/danaco/uslugi/frankenphp",
    "valkey": "/danaco/uslugi/valkey",
    "qdrant": "/danaco/uslugi/qdrant",
    "languagetool": "/danaco/uslugi/languagetool",
    "tika": "serwery/tika",
    "node": "kod/node",
    "java": "kod/java/jdk-21",
    "java-uslugi": "/danaco/uslugi/java/jdk-21",
    "jdk-21": "kod/java/jdk-21",
    "android-sdk": "kod/android/sdk",
    "flutter": "kod/flutter",
    "uv-pythony": "kod/python/interpretery",
    "ffmpeg": "wideo/ffmpeg/program",
    "realesrgan": "obraz/realesrgan/program",
    "playwright": "web/playwright",
    "mowa": "dzwiek/mowa/srodowisko",
    "web": "zasoby/web",
    "web-biblioteki": "zasoby/web-biblioteki",
    "kroje": "zasoby/kroje",
    "grafika": "zasoby/grafika",
    "ruch": "zasoby/motion",
    "media": "zasoby/media",
    "zasoby-3d": "zasoby/3d",
}


def katalog_programu(pozycja: str, korzen: Path | None = None, uslugi: Path | None = None) -> Path:
    """Katalog pozycji, bez zaglądania na dysk.

    ``korzen`` zastępuje ``PROGRAMY``, a ``uslugi`` — ``USLUGI`` (testy na katalogu tymczasowym).
    """
    sciezka = UKLAD[pozycja]
    if sciezka.startswith("/"):
        return (uslugi or USLUGI) / Path(sciezka).relative_to(USLUGI)
    return (korzen or PROGRAMY) / sciezka


def sciezka_programu(
    pozycja: str,
    *czesci: str,
    nadpisanie: str | os.PathLike[str] | None = None,
    korzen: Path | None = None,
    uslugi: Path | None = None,
) -> Path:
    """Ścieżka w katalogu pozycji (``czesci`` względem niego).

    ``nadpisanie`` — wartość ustawienia albo zmiennej środowiska; niepusta wygrywa z katalogiem
    pozycji.
    """
    if nadpisanie:
        return Path(nadpisanie)
    return katalog_programu(pozycja, korzen, uslugi).joinpath(*czesci)
