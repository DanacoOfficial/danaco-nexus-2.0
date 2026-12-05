# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/agent-domain/src/nexus_agent/tools/program_results.py
# Responsibility:   Implements program_results.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl

"""Wyniki programu: stałe limitów, wykrywanie nowych plików, podglądy i skróty wyjścia."""

from __future__ import annotations

import contextlib
import fnmatch
import hashlib
import os
import stat
from pathlib import Path

import pymupdf
from PIL import Image

from nexus_agent.tools.base import (
    image_preview,
)
from nexus_agent.tools.common import (
    render_pdf_page,
)

#: Stała opisuje szkic strony (``strona``) i projekt modułu Kod (``projekt``) w katalogu roboczym
#: programu.
SITE_DIRECTORY = "strona"


PROJECT_DIRECTORY = "projekt"


MAX_OUTPUT = 6000


MAX_PREVIEWS = 4


PREVIEW = 1024


IMAGES = frozenset({".png", ".jpg", ".jpeg", ".webp", ".gif", ".bmp", ".tif", ".tiff"})


def _digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _state(directory: Path) -> dict[str, tuple[int, int]]:
    """Funkcja zwraca rozmiar i czas zmiany każdego zwykłego pliku — do rozpoznania wyników."""
    state: dict[str, tuple[int, int]] = {}
    for path in _regular_files(directory):
        description = path.lstat()
        state[str(path.relative_to(directory))] = (description.st_size, description.st_mtime_ns)
    return state


def _regular_files(directory: Path) -> list[Path]:
    """Funkcja zwraca zwykłe pliki katalogu roboczego, bez ukrytych ścieżek, bez wchodzenia w
    dowiązania."""
    files: list[Path] = []
    for root, directories, names in os.walk(directory, followlinks=False):
        directories[:] = [name for name in directories if not name.startswith(".")]
        for name in names:
            path = Path(root) / name
            if name.startswith(".") or not stat.S_ISREG(path.lstat().st_mode):
                continue
            files.append(path)
    return sorted(files)


def _results(
    directory: Path, before: dict[str, tuple[int, int]], patterns: list[str]
) -> list[Path]:
    """Funkcja zwraca pliki nowe i zmienione przez program, zawężone wzorcami.

    Pliki strony (``strona/``) wracają do szkicu strony, a nie do rozmowy; projekt modułu Kod
    (``projekt/``) jest tylko do odczytu i poza piaskownicą jego punkt montowania jest pusty.
    """
    results = []
    for path in _regular_files(directory):
        relative = str(path.relative_to(directory))
        if relative.split("/", 1)[0] in (SITE_DIRECTORY, PROJECT_DIRECTORY):
            continue
        # Baza SQLite „w pamięci” zapisana przez bibliotekę programu jako plik (na przykład
        # „:memory:.ses”)
        # — nigdy nie jest wynikiem, a w rozmowie wyglądała na zepsuty plik użytkownika.
        if path.name.startswith(":memory:"):
            continue
        description = path.lstat()
        if before.get(relative) == (description.st_size, description.st_mtime_ns):
            continue
        if patterns and not any(
            fnmatch.fnmatch(path.name, w) or fnmatch.fnmatch(relative, w) for w in patterns
        ):
            continue
        results.append(path)
    return results


def _previews(files: list[Path]) -> list[bytes]:
    """Funkcja zwraca podglądy do oceny wyniku: kilka obrazów i pierwszą stronę pierwszego PDF-u."""
    previews: list[bytes] = []
    for path in files:
        if len(previews) >= MAX_PREVIEWS:
            break
        with contextlib.suppress(Exception):
            if path.suffix.lower() in IMAGES:
                previews.append(image_preview(Image.open(path), PREVIEW))
    pdf = next((path for path in files if path.suffix.lower() == ".pdf"), None)
    if pdf is not None:
        with contextlib.suppress(Exception), pymupdf.open(pdf) as document:
            previews.append(image_preview(render_pdf_page(document, 0, PREVIEW), PREVIEW))
    return previews


def _tail(text: str) -> str:
    text = (text or "").strip()
    return text if len(text) <= MAX_OUTPUT else "…" + text[-MAX_OUTPUT:]


def _file_tail(path: Path) -> str:
    """Funkcja zwraca koniec dziennika programu — czytany od końca, bez wczytywania całości."""
    try:
        with path.open("rb") as file:
            file.seek(0, os.SEEK_END)
            size = file.tell()
            file.seek(max(0, size - 4 * MAX_OUTPUT))
            text = file.read().decode("utf-8", errors="replace")
    except OSError:
        return ""
    return _tail(text if size <= 4 * MAX_OUTPUT else "…" + text)

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
