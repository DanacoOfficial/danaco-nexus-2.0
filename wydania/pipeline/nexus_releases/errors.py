# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
"""Wyjątki potoku wydań; każdy niesie kod wyjścia polecenia."""

from __future__ import annotations


class BladWydania(Exception):
    """Operacja nie mogła się odbyć; stan rejestru został nietknięty albo spójny."""

    kod_wyjscia = 1


class BladUzycia(BladWydania):
    """Niepoprawny argument albo ustawienie."""

    kod_wyjscia = 2


class BlokadaZajeta(BladWydania):
    """Blokada kanału nie zwolniła się w dozwolonym czasie."""


class BrakWersji(BladWydania):
    """Wskazanej wersji albo pozycji poprzedniej nie ma w rejestrze."""


class BladIntegralnosci(BladWydania):
    """Zawartość wersji różni się od jej manifestu."""
