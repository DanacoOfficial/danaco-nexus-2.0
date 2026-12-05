# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
"""Wyjątki potoku wydań; każdy niesie kod wyjścia polecenia."""

from __future__ import annotations


class ReleaseError(Exception):
    """Operacja nie mogła się odbyć; stan rejestru został nietknięty albo spójny."""

    exit_code = 1


class UsageError(ReleaseError):
    """Niepoprawny argument albo ustawienie."""

    exit_code = 2


class LockBusy(ReleaseError):
    """Blokada kanału nie zwolniła się w dozwolonym czasie."""


class VersionNotFound(ReleaseError):
    """Wskazanej wersji albo pozycji poprzedniej nie ma w rejestrze."""


class IntegrityError(ReleaseError):
    """Zawartość wersji różni się od jej manifestu."""
