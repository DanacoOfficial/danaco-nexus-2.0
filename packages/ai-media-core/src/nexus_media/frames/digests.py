# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/ai-media-core/src/nexus_media/frames/digests.py
# Responsibility:   Implements digests.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Sumy SHA-256 klatek."""

from __future__ import annotations

import hashlib
from collections.abc import Iterable
from pathlib import Path

from .protocol import FRAME_NAME_DIGITS


def frame_path(directory: Path, index: int) -> Path:
    """Funkcja zwraca ścieżkę pliku klatki o podanym numerze."""
    return directory / f"{index:0{FRAME_NAME_DIGITS}d}.png"


def frame_digest(directory: Path, index: int) -> str:
    """Funkcja zwraca sumę SHA-256 pliku klatki."""
    return hashlib.sha256(frame_path(directory, index).read_bytes()).hexdigest()


def frame_digests(directory: Path, indices: Iterable[int]) -> dict[int, str]:
    """Funkcja zwraca sumy SHA-256 wskazanych klatek."""
    return {index: frame_digest(directory, index) for index in indices}

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
