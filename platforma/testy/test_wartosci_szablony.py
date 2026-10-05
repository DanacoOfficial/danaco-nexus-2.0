"""Plik wartości serwera i symbole szablonów muszą się zgadzać w obie strony."""

from __future__ import annotations

import re

from sciezki import SZABLONY, SZABLONY_KONFIGURACJI, wartosci_ns341156

#: Wartości, które nie są symbolami szablonów, tylko ustawieniami czytanymi przez inny kod:
#: kontrolę „limit czasu zadania” w `doctor` i skrypt przedsionka chmury w nexus-ai.
POZA_SZABLONAMI = {"LIMIT_CZASU_ZADANIA_MIN", "PRZEDSIONEK_CHMURA_ADRES"}


def _symbole() -> set[str]:
    symbole: set[str] = set()
    for plik in SZABLONY.glob("*.szablon"):
        symbole |= set(re.findall(r"@\??([A-Z][A-Z0-9_]*)@", plik.read_text(encoding="utf-8")))
    for plik in SZABLONY_KONFIGURACJI.rglob("*.szablon"):
        symbole |= set(re.findall(r"\{\{([A-Z][A-Z0-9_]*)\}\}", plik.read_text(encoding="utf-8")))
    return symbole


def test_kazdy_symbol_szablonow_ma_wartosc_a_wartosc_ma_czytelnika() -> None:
    symbole = _symbole()
    wartosci = set(wartosci_ns341156())
    assert symbole <= wartosci, symbole - wartosci
    assert wartosci - symbole == POZA_SZABLONAMI, (wartosci - symbole) ^ POZA_SZABLONAMI
