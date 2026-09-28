"""Ścieżki programów serwera w obu układach katalogu ``/danaco/programy``.

Na ns341156 programy leżą według dziedzin (``uslugi/postgresql``, ``kod/node``,
``zasoby/web``…), a ns3066572 zostaje do przeprowadzki przy starym układzie
(``postgresql-18``, ``node``, ``web``…). Kod pyta o pozycję i dostaje katalog w tym układzie,
w którym pozycja na serwerze leży: najpierw nowym, potem starym; gdy nie ma żadnego — nowy.
Katalogi ``bin/``, ``modele/`` i ``katalog/`` nie zmieniają miejsca, więc ich tu nie ma.

Rozstrzyga katalog pozycji, a nie pełna ścieżka: plik w środku (np. blokada Fluttera) może
jeszcze nie istnieć, a i tak ma leżeć w katalogu, który na serwerze jest.

Moduł korzysta tylko z biblioteki standardowej — wczytują go też skrypty spoza pakietu
``nexus`` (``frontend/scripts``) i testy plików wartości jednostek systemd.
"""

from __future__ import annotations

import os
from pathlib import Path

#: Wspólny katalog programów serwera.
PROGRAMY = Path("/danaco/programy")

#: Pozycja → (nowy układ, stary układ), ścieżki względem ``PROGRAMY``
#: (mapa przeprowadzki; w starym układzie ``java`` to JDK 17, w nowym zastępuje go JDK 21).
UKLAD: dict[str, tuple[str, str]] = {
    "postgresql": ("uslugi/postgresql", "postgresql-18"),
    "frankenphp": ("uslugi/frankenphp", "frankenphp"),
    "valkey": ("uslugi/valkey", "valkey"),
    "qdrant": ("uslugi/qdrant", "qdrant"),
    "languagetool": ("uslugi/languagetool", "languagetool"),
    "tika": ("uslugi/tika", "tika"),
    "node": ("kod/node", "node"),
    "java": ("kod/java/jdk-21", "java"),
    "jdk-21": ("kod/java/jdk-21", "jdk-21"),
    "android-sdk": ("kod/android/sdk", "android-sdk"),
    "flutter": ("kod/flutter", "flutter"),
    "uv-pythony": ("kod/python/interpretery", "uv-pythony"),
    "ffmpeg": ("wideo/ffmpeg/program", "ffmpeg"),
    "realesrgan": ("obraz/realesrgan/program", "realesrgan"),
    "playwright": ("web/playwright", "playwright"),
    "mowa": ("dzwiek/mowa/srodowisko", "srodowiska/mowa"),
    "web": ("zasoby/web", "web"),
    "web-biblioteki": ("zasoby/web-biblioteki", "web-biblioteki"),
    "kroje": ("zasoby/kroje", "kroje"),
    "grafika": ("zasoby/grafika", "grafika"),
    "ruch": ("zasoby/motion", "motion-zasoby"),
    "media": ("zasoby/media", "media-zasoby"),
    "zasoby-3d": ("zasoby/3d", "zasoby-3d"),
}


def katalog_programu(pozycja: str, korzen: Path | None = None) -> Path:
    """Katalog pozycji: nowy układ, jeśli istnieje, inaczej stary, a bez obu — nowy."""
    k = korzen or PROGRAMY
    nowa, stara = UKLAD[pozycja]
    if (k / nowa).exists() or not (k / stara).exists():
        return k / nowa
    return k / stara


def sciezka_programu(
    pozycja: str,
    *czesci: str,
    nadpisanie: str | os.PathLike[str] | None = None,
    korzen: Path | None = None,
) -> Path:
    """Ścieżka w katalogu pozycji (``czesci`` względem niego).

    ``nadpisanie`` — wartość ustawienia albo zmiennej środowiska; niepusta wygrywa bez
    sprawdzania, tak jak dotąd wygrywała z wartością domyślną.
    """
    if nadpisanie:
        return Path(nadpisanie)
    return katalog_programu(pozycja, korzen).joinpath(*czesci)
