# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
"""Plik wartości jednostek i symbole szablonów muszą się zgadzać w obie strony."""

from __future__ import annotations

import re
from collections import defaultdict

from paths import SZABLONY, WARTOSCI_JEDNOSTEK, wartosci_katalogu


def test_kazdy_symbol_szablonow_ma_wartosc_a_wartosc_ma_czytelnika() -> None:
    symbole: dict[str, set[str]] = defaultdict(set)
    wartosci: dict[str, set[str]] = {}
    for katalog, plik in WARTOSCI_JEDNOSTEK.items():
        wartosci[plik] = set(wartosci_katalogu(katalog))
        for szablon in (SZABLONY / katalog).glob("*.template"):
            symbole[plik] |= set(
                re.findall(r"@\??([A-Z][A-Z0-9_]*)@", szablon.read_text(encoding="utf-8"))
            )
    for plik, uzyte in symbole.items():
        assert uzyte <= wartosci[plik], (plik, uzyte - wartosci[plik])
        assert wartosci[plik] == uzyte, (plik, wartosci[plik] - uzyte)


def test_kazdy_podkatalog_szablonow_jednostek_ma_plik_wartosci() -> None:
    """Podkatalog z symbolami `@NAZWA@` (poza `components/`, renderowanym z rejestru) musi być w mapie."""
    z_symbolami = {
        katalog.name
        for katalog in SZABLONY.iterdir()
        if katalog.is_dir()
        and katalog.name != "components"
        and any(
            re.search(r"@\??[A-Z][A-Z0-9_]*@", szablon.read_text(encoding="utf-8"))
            for szablon in katalog.glob("*.template")
        )
    }
    assert z_symbolami <= set(WARTOSCI_JEDNOSTEK), z_symbolami - set(WARTOSCI_JEDNOSTEK)
