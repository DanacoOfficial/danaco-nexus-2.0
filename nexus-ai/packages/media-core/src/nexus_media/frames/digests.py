"""Sumy SHA-256 klatek."""

from __future__ import annotations

import hashlib
from collections.abc import Iterable
from pathlib import Path

from .protocol import FRAME_NAME_DIGITS


def frame_path(directory: Path, index: int) -> Path:
    """Ścieżka pliku klatki o podanym numerze."""
    return directory / f"{index:0{FRAME_NAME_DIGITS}d}.png"


def frame_digest(directory: Path, index: int) -> str:
    """Suma SHA-256 pliku klatki."""
    return hashlib.sha256(frame_path(directory, index).read_bytes()).hexdigest()


def frame_digests(directory: Path, indices: Iterable[int]) -> dict[int, str]:
    """Sumy SHA-256 wskazanych klatek."""
    return {index: frame_digest(directory, index) for index in indices}
