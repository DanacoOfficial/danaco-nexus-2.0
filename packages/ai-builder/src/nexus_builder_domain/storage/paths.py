# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/ai-builder/src/nexus_builder_domain/storage/paths.py
# Responsibility:   Implements paths.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Walidacja adresów stron i ścieżek plików; odrzuca `..`, ukryte segmenty i ścieżki bezwzględne."""

from __future__ import annotations

import mimetypes
import re
from pathlib import PurePosixPath

from nexus_builder_domain.storage.errors import SiteError
from nexus_builder_domain.storage.limits import SiteLimits

ADDRESS = re.compile(r"^[a-z0-9](?:[a-z0-9-]{0,46}[a-z0-9])?$")
SEGMENT = re.compile(r"^[A-Za-z0-9_][A-Za-z0-9._-]{0,99}$")
TEXT_SUFFIXES = frozenset(
    {
        ".html",
        ".htm",
        ".css",
        ".js",
        ".mjs",
        ".json",
        ".svg",
        ".txt",
        ".md",
        ".xml",
        ".webmanifest",
        ".csv",
    }
)
BINARY_SUFFIXES = frozenset(
    {
        ".png",
        ".jpg",
        ".jpeg",
        ".gif",
        ".webp",
        ".avif",
        ".ico",
        ".woff",
        ".woff2",
        ".ttf",
        ".otf",
        ".mp4",
        ".webm",
        ".mp3",
        ".ogg",
        ".pdf",
    }
)
ALLOWED_SUFFIXES = TEXT_SUFFIXES | BINARY_SUFFIXES
DEFAULT_MEDIA_TYPE = "application/octet-stream"
EXTRA_MEDIA_TYPES = {
    ".mjs": "text/javascript",
    ".webmanifest": "application/manifest+json",
    ".avif": "image/avif",
    ".woff": "font/woff",
    ".woff2": "font/woff2",
    ".ttf": "font/ttf",
    ".otf": "font/otf",
}


def check_address(address: str) -> str:
    """Zwraca poprawny adres strony (małe litery, cyfry, łączniki) albo zgłasza `SiteError`."""
    value = (address or "").strip().lower()
    if not ADDRESS.fullmatch(value):
        raise SiteError(
            f"Nieprawidłowy adres strony: {address!r}. "
            "Dozwolone: małe litery a–z, cyfry i łączniki "
            "(do 48 znaków, bez łącznika na początku i końcu)."
        )
    return value


def check_path(path: str, limits: SiteLimits | None = None, allow_empty: bool = False) -> str:
    """Normalizuje ścieżkę pliku strony (`css/style.css`); odrzuca niebezpieczne ścieżki."""
    max_depth = (limits or SiteLimits()).max_depth
    raw = (path or "").strip()
    if "\\" in raw or "\x00" in raw or raw.startswith("/") or re.match(r"^[A-Za-z]:", raw):
        raise SiteError(
            f"Nieprawidłowa ścieżka pliku: {path!r} (tylko ścieżki względne z ukośnikiem '/')."
        )
    parts = [part for part in PurePosixPath(raw).parts if part not in ("", ".")]
    if not parts:
        if allow_empty:
            return ""
        raise SiteError("Podaj ścieżkę pliku, np. index.html albo css/style.css.")
    if len(parts) > max_depth:
        raise SiteError(f"Ścieżka {path!r} jest zbyt głęboka (najwyżej {max_depth} poziomów).")
    for part in parts:
        if part == ".." or not SEGMENT.fullmatch(part):
            raise SiteError(
                f"Nieprawidłowa ścieżka pliku: {path!r}. "
                "Dozwolone znaki: litery a–z, cyfry, '.', '_', '-'; bez '..' i plików ukrytych."
            )
    return "/".join(parts)


def check_file_path(path: str, limits: SiteLimits | None = None) -> str:
    """Funkcja zwraca ścieżkę pliku z dozwolonym rozszerzeniem."""
    normalized = check_path(path, limits)
    suffix = PurePosixPath(normalized).suffix.lower()
    if suffix not in ALLOWED_SUFFIXES:
        allowed = ", ".join(sorted(ALLOWED_SUFFIXES))
        raise SiteError(
            f"Niedozwolony typ pliku {suffix or '(brak rozszerzenia)'}. Dozwolone: {allowed}."
        )
    return normalized


def is_text_path(path: str) -> bool:
    return PurePosixPath(path).suffix.lower() in TEXT_SUFFIXES


def media_type(path: str) -> str:
    """Funkcja wyznacza typ MIME pliku strony z rozszerzenia."""
    suffix = PurePosixPath(path).suffix.lower()
    return (
        EXTRA_MEDIA_TYPES.get(suffix) or mimetypes.guess_type(f"x{suffix}")[0] or DEFAULT_MEDIA_TYPE
    )

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
