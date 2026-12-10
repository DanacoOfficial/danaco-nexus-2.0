# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/cloud-api/src/nexus_cloud/files/paths.py
# Responsibility:   Implements paths.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-10
# License:          see the LICENSE file or https://www.danaco-group.pl

"""Ścieżki plików względne do korzenia konta: postać kanoniczna i odrzucenie wyjścia poza konto.

Postać kanoniczna zaczyna się od ``/`` i nie kończy się ukośnikiem (korzeń konta to ``/``).
Segmenty ``.`` i puste znikają, a segment ``..``, znak NUL, znaki sterujące i segment dłuższy niż
``MAX_SEGMENT`` znaków dają błąd 400.
"""

from nexus_api_contracts.problems import ProblemError

ROOT = "/"

#: Ścieżka ma najwyżej tyle znaków po normalizacji.
MAX_PATH = 4096

#: Nazwa jednego pliku albo folderu ma najwyżej tyle znaków (limit Nextclouda).
MAX_SEGMENT = 255


def _invalid(detail: str) -> ProblemError:
    return ProblemError("bad-request", detail)


def normalize(path: str) -> str:
    """Funkcja zwraca ścieżkę w postaci kanonicznej albo zgłasza ``bad-request``."""
    if any(ord(char) < 32 or ord(char) == 127 for char in path):
        raise _invalid("Ścieżka zawiera znaki sterujące.")
    segments = [segment for segment in path.split("/") if segment not in ("", ".")]
    if ".." in segments:
        raise _invalid("Ścieżka nie może wychodzić poza dysk konta.")
    if any(len(segment) > MAX_SEGMENT for segment in segments):
        raise _invalid(f"Nazwa pliku ma najwyżej {MAX_SEGMENT} znaków.")
    canonical = ROOT + "/".join(segments)
    if len(canonical) > MAX_PATH:
        raise _invalid(f"Ścieżka ma najwyżej {MAX_PATH} znaków.")
    return canonical


def item(path: str) -> str:
    """Funkcja zwraca ścieżkę pliku albo folderu; korzeń konta jest tu błędem 400."""
    canonical = normalize(path)
    if canonical == ROOT:
        raise _invalid("Operacja wymaga pliku albo folderu, a nie korzenia dysku.")
    return canonical


def parent(path: str) -> str:
    """Funkcja zwraca folder nadrzędny ścieżki kanonicznej."""
    head, _, _ = path.rpartition("/")
    return head or ROOT


def name(path: str) -> str:
    """Funkcja zwraca ostatni segment ścieżki kanonicznej (pusty dla korzenia)."""
    return path.rpartition("/")[2]


# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
