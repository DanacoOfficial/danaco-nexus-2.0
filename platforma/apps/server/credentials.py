# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
"""Wiersze `LoadCredential=` jednostek systemd z manifestu sekretów składnika.

Usługa czyta sekret z `$CREDENTIALS_DIRECTORY/<nazwa>`; systemd kopiuje plik z katalogu `sekrety/`
(0700 root) do prywatnego katalogu jednostki, więc konto usługi nie ma dostępu do `sekrety/`.
"""

from __future__ import annotations

from collections.abc import Iterable
from pathlib import Path
from typing import Any

from .secrets_manifest import KORZEN_SRODOWISK, WLASCICIELE_WYJATKI, katalog_sekretow


def nazwy_dla_uslugi(skladnik: dict[str, Any]) -> list[str]:
    """Sekrety składnika dla jednostek usług; pliki testu dymnego czyta konto potoku, nie usługa."""
    return [nazwa for nazwa in skladnik["sekrety"] if nazwa not in WLASCICIELE_WYJATKI]


def wiersze_load_credential(
    skladnik: dict[str, Any],
    srodowisko: str,
    korzen: Path = KORZEN_SRODOWISK,
    nazwy: Iterable[str] | None = None,
) -> list[str]:
    """Wiersze `LoadCredential=<nazwa>:<ścieżka>` w kolejności manifestu składnika."""
    katalog = katalog_sekretow(korzen, srodowisko, skladnik["id_kodu"])
    wybrane = nazwy_dla_uslugi(skladnik) if nazwy is None else list(nazwy)
    nieznane = sorted(set(wybrane) - set(skladnik["sekrety"]))
    if nieznane:
        raise ValueError(f"{skladnik['id_kodu']}: nazwy spoza manifestu: {', '.join(nieznane)}")
    return [f"LoadCredential={nazwa}:{katalog / nazwa}" for nazwa in wybrane]
