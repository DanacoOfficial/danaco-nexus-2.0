# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/platform-server/src/platform_server/files.py
# Responsibility:   Implements files.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Zapis atomowy i porównanie plików wynikowych rendererów."""

from __future__ import annotations

import difflib
import os
import tempfile
from collections.abc import Iterator
from pathlib import Path


def czytaj(sciezka: Path) -> str:
    """Treść pliku bez zmiany końców wierszy: wynik ma być zgodny co do bajtu."""
    with open(sciezka, encoding="utf-8", newline="") as plik:
        return plik.read()


def zapisz_atomowo(cel: Path, tekst: str, tryb: int) -> None:
    """Zapis przez plik tymczasowy w katalogu celu: usługa nie przeczyta połowy pliku."""
    cel.parent.mkdir(parents=True, exist_ok=True)
    deskryptor, tymczasowy = tempfile.mkstemp(dir=cel.parent, prefix=f".{cel.name}.")
    try:
        with os.fdopen(deskryptor, "w", encoding="utf-8", newline="") as plik:
            plik.write(tekst)
        os.chmod(tymczasowy, tryb)
        os.replace(tymczasowy, cel)
    except BaseException:
        Path(tymczasowy).unlink(missing_ok=True)
        raise


def roznica(
    obecny: str, oczekiwany: str, nazwa_obecnego: str, nazwa_oczekiwanego: str
) -> Iterator[str]:
    """Różnica w formacie unified; pusta, gdy treści są równe."""
    return difflib.unified_diff(
        obecny.splitlines(keepends=True),
        oczekiwany.splitlines(keepends=True),
        nazwa_obecnego,
        nazwa_oczekiwanego,
    )

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
