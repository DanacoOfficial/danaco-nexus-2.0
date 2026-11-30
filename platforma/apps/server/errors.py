# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
"""Wyjątki instalatora serwera i kody wyjścia poleceń."""

from __future__ import annotations

KOD_BLAD = 1
KOD_ARGUMENTY = 2
KOD_SUMA = 3


class BladInstalacji(RuntimeError):
    """Operacja instalatora nie może być dokończona."""

    kod = KOD_BLAD


class BladBlokady(BladInstalacji):
    """Plik blokady programów albo plan kont jest niepoprawny."""

    kod = KOD_ARGUMENTY


class BladSumy(BladInstalacji):
    """Pobrane archiwum ma inną sumę SHA-256 albo rozmiar niż w pliku blokady."""

    kod = KOD_SUMA
