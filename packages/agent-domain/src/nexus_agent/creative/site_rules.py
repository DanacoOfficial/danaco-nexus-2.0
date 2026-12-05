# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/agent-domain/src/nexus_agent/creative/site_rules.py
# Responsibility:   Implements site_rules.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl

"""Reguły stron użytkownika: adresy, ścieżki, dozwolone typy plików, limity i zapis atomowy."""

from __future__ import annotations

import os
import re
import tempfile
import uuid
from datetime import UTC, datetime
from pathlib import Path, PurePosixPath
from typing import Any

from nexus_agent.db import ADMIN_OWNER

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


MAX_DEPTH = 8


MAX_TEXT_BYTES = 2 * 1024 * 1024


MAX_FILE_BYTES = 50 * 1024 * 1024


MAX_FILES = 2000


MAX_VERSIONS = 50


PLACEHOLDER = """<!doctype html>
<html lang="pl">
<head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title>
<style>body{{margin:0;min-height:100vh;display:grid;place-items:center;font-family:system-ui,sans-serif;
background:#f4f4f5;color:#52525b}}</style></head>
<body><p>Strona „{title}” jest w przygotowaniu…</p></body>
</html>
"""


class SiteError(ValueError):
    """Wyjątek oznacza nieprawidłową operację na stronie (komunikat dla użytkownika lub modelu)."""


def site_owner(meta: dict[str, Any]) -> uuid.UUID:
    """Konto, do którego należy strona; strony sprzed wykazu należą do właściciela instalacji."""
    try:
        return uuid.UUID(str(meta.get("owner_id")))
    except ValueError:
        return ADMIN_OWNER


def now_iso() -> str:
    """Funkcja zwraca bieżący czas UTC w formacie ISO 8601."""
    return datetime.now(UTC).isoformat(timespec="seconds")


def check_address(address: str) -> str:
    """Zwraca poprawny adres strony (małe litery, cyfry, łączniki) albo zgłasza ``SiteError``."""
    value = (address or "").strip().lower()
    if not ADDRESS.fullmatch(value):
        raise SiteError(
            f"Nieprawidłowy adres strony: {address!r}. Dozwolone: małe litery a–z, cyfry i "
            f"łączniki "
            "(do 48 znaków, bez łącznika na początku i końcu)."
        )
    return value


def check_path(path: str, allow_empty: bool = False) -> str:
    """Normalizuje ścieżkę pliku strony (``css/style.css``); odrzuca niebezpieczne ścieżki."""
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
    if len(parts) > MAX_DEPTH:
        raise SiteError(f"Ścieżka {path!r} jest zbyt głęboka (najwyżej {MAX_DEPTH} poziomów).")
    for part in parts:
        if part == ".." or not SEGMENT.fullmatch(part):
            raise SiteError(
                f"Nieprawidłowa ścieżka pliku: {path!r}. Dozwolone znaki: litery a–z, cyfry, '.', "
                f"'_', '-'; "
                "bez '..' i plików ukrytych."
            )
    return "/".join(parts)


def check_file_path(path: str) -> str:
    """Funkcja zwraca ścieżkę pliku z dozwolonym rozszerzeniem."""
    normalized = check_path(path)
    suffix = PurePosixPath(normalized).suffix.lower()
    if suffix not in ALLOWED_SUFFIXES:
        allowed = ", ".join(sorted(ALLOWED_SUFFIXES))
        raise SiteError(
            f"Niedozwolony typ pliku {suffix or '(brak rozszerzenia)'}. Dozwolone: {allowed}."
        )
    return normalized


def _write_atomic(target: Path, data: bytes) -> None:
    target.parent.mkdir(parents=True, exist_ok=True)
    handle, temporary = tempfile.mkstemp(dir=target.parent, prefix=".zapis-")
    try:
        with os.fdopen(handle, "wb") as output:
            output.write(data)
        os.replace(temporary, target)
    except BaseException:
        Path(temporary).unlink(missing_ok=True)
        raise


def _tree_size(root: Path) -> tuple[int, int]:
    size = count = 0
    if root.is_dir():
        for item in root.rglob("*"):
            if item.is_file() and not item.is_symlink():
                size += item.stat().st_size
                count += 1
    return size, count

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
