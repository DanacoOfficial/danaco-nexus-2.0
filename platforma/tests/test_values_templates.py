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
