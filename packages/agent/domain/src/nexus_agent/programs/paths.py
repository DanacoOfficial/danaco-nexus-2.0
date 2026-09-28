"""Ścieżki programów serwera w obu układach: nowym (ns341156) i starym (ns3066572).

Na ns341156 programy leżą w ``/danaco/programy`` według dziedzin (``serwery/tika``, ``kod/node``,
``zasoby/web``…), a usługi, na których działa sam Nexus (PostgreSQL, Valkey, Qdrant, FrankenPHP,
LanguageTool), poza katalogiem programów — w ``/danaco/uslugi/<usługa>``. ns3066572 zostaje
do przeprowadzki przy starym układzie (``postgresql-18``, ``node``, ``web``…). Kod pyta
o pozycję i dostaje katalog w tym układzie, w którym pozycja na serwerze leży: najpierw nowym,
potem starym; gdy nie ma żadnego — nowy. Katalogi ``bin/``, ``modele/`` i ``katalog/`` nie
zmieniają miejsca, więc ich tu nie ma.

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
#: Usługi infrastruktury Nexusa na ns341156 — poza katalogiem programów, niewidoczne dla agenta.
USLUGI = Path("/danaco/uslugi")

#: Pozycja → (nowy układ, stary układ). Stary układ zawsze względem ``PROGRAMY``; nowy względem
#: ``PROGRAMY`` albo bezwzględnie w ``USLUGI`` (mapa przeprowadzki; w starym układzie ``java``
#: to JDK 17, w nowym zastępuje go JDK 21). ``java`` to JDK agenta i narzędzi (Tika),
#: ``java-uslugi`` — własny JDK usług Nexusa (LanguageTool); na starym serwerze to ten sam JDK 17.
UKLAD: dict[str, tuple[str, str]] = {
    "postgresql": ("/danaco/uslugi/postgresql", "postgresql-18"),
    "frankenphp": ("/danaco/uslugi/frankenphp", "frankenphp"),
    "valkey": ("/danaco/uslugi/valkey", "valkey"),
    "qdrant": ("/danaco/uslugi/qdrant", "qdrant"),
    "languagetool": ("/danaco/uslugi/languagetool", "languagetool"),
    "tika": ("serwery/tika", "tika"),
    "node": ("kod/node", "node"),
    "java": ("kod/java/jdk-21", "java"),
    "java-uslugi": ("/danaco/uslugi/java/jdk-21", "java"),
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


def katalogi_ukladow(
    pozycja: str, korzen: Path | None = None, uslugi: Path | None = None
) -> tuple[Path, Path]:
    """Pełne ścieżki pozycji (nowy układ, stary układ) bez zaglądania na dysk.

    ``korzen`` zastępuje ``PROGRAMY``, a ``uslugi`` — ``USLUGI`` (testy na katalogu tymczasowym).
    """
    k = korzen or PROGRAMY
    nowa, stara = UKLAD[pozycja]
    if nowa.startswith("/"):
        nowy = (uslugi or USLUGI) / Path(nowa).relative_to(USLUGI)
    else:
        nowy = k / nowa
    return nowy, k / stara


def katalog_programu(pozycja: str, korzen: Path | None = None, uslugi: Path | None = None) -> Path:
    """Katalog pozycji: nowy układ, jeśli istnieje, inaczej stary, a bez obu — nowy."""
    nowy, stary = katalogi_ukladow(pozycja, korzen, uslugi)
    if nowy.exists() or not stary.exists():
        return nowy
    return stary


def sciezka_programu(
    pozycja: str,
    *czesci: str,
    nadpisanie: str | os.PathLike[str] | None = None,
    korzen: Path | None = None,
    uslugi: Path | None = None,
) -> Path:
    """Ścieżka w katalogu pozycji (``czesci`` względem niego).

    ``nadpisanie`` — wartość ustawienia albo zmiennej środowiska; niepusta wygrywa bez
    sprawdzania, tak jak dotąd wygrywała z wartością domyślną.
    """
    if nadpisanie:
        return Path(nadpisanie)
    return katalog_programu(pozycja, korzen, uslugi).joinpath(*czesci)
