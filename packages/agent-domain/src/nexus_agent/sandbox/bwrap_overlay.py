# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/agent-domain/src/nexus_agent/sandbox/bwrap_overlay.py
# Responsibility:   Implements bwrap_overlay.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl

"""Warstwy zapisu nad katalogami tylko do odczytu: SDK, Chrome i sprzątanie drzew."""

from __future__ import annotations

import contextlib
import os
import shutil
from dataclasses import dataclass
from pathlib import Path

from nexus_agent.sandbox.bwrap_constants import CHROME, CHROME_VARIABLES, SDK_WRITE


@dataclass(frozen=True)
class Overlay:
    """Klasa opisuje warstwę overlay nad katalogiem programu: ``cel`` (dolna, tylko do odczytu),
    ``gora`` i ``praca``."""

    target: Path
    upper: Path
    work: Path


def sdk_write(directory: Path) -> tuple[tuple[Path, Path] | Overlay, ...]:
    """Funkcja zwraca miejsca zapisu programów w ``katalog`` — dla ``polecenie(pliki=…)``.

    Nic nie jest kopiowane: plik blokady jest pusty, a warstwy overlay mają puste katalogi ``gora``
    i ``praca`` (ten sam system plików — wymóg overlay). ``katalog`` ma być świeży i niewidoczny dla
    żadnej działającej piaskownicy (``tempfile.mkdtemp`` w katalogu zadania): zakłada go proces
    roboczy poza piaskownicą, a dowiązanie podłożone w katalogu z prawem zapisu skierowałoby zapis
    poza niego. Punkty, których w łańcuchu nie ma (serwer bez Fluttera, CI), są pomijane.
    """
    place: list[tuple[Path, Path] | Overlay] = []
    for target, name in SDK_WRITE:
        slot = directory / name
        if target.is_file():
            slot.touch()
            place.append((slot, target))
        elif target.is_dir():
            (slot / "upper").mkdir(parents=True)
            (slot / "work").mkdir()
            place.append(Overlay(target=target, upper=slot / "upper", work=slot / "work"))
    return tuple(place)


def delete_tree(path: Path) -> None:
    """Funkcja wywołuje ``shutil.rmtree`` także dla katalogu roboczego warstwy overlay.

    Jądro zakłada w katalogu roboczym overlay (``Nakladka.praca``) podkatalog ``work`` z prawami
    000; ``rmtree`` nie wejdzie do niego i zostawiłby całe drzewo zadania. Katalogi bez prawa
    odczytu (własne konta) dostają je przed usunięciem.
    """
    for root, directories, _files in os.walk(path):
        for name in directories:
            full = os.path.join(root, name)
            if not os.path.islink(full) and not os.access(full, os.R_OK | os.W_OK | os.X_OK):
                with contextlib.suppress(OSError):
                    os.chmod(full, 0o700)
    shutil.rmtree(path, ignore_errors=True)


def chrome_overlay(directory: Path) -> dict[str, str]:
    """Zakłada ``katalog/chrome`` (Chrome z ``--no-sandbox``) i zwraca zmienne, które go wskazują.

    ``katalog`` musi być widoczny w piaskownicy pod tą samą ścieżką i świeży (zasady jak w
    ``zapis_sdk``). Gdy na serwerze nie ma Chrome, funkcja zwraca pusty słownik.
    """
    if not CHROME.exists():
        return {}
    directory.mkdir(parents=True, exist_ok=True)
    overlay = directory / "chrome"
    overlay.write_text(f'#!/bin/sh\nexec {CHROME} --no-sandbox "$@"\n', encoding="utf-8")
    overlay.chmod(0o755)
    return dict.fromkeys(CHROME_VARIABLES, str(overlay))

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
