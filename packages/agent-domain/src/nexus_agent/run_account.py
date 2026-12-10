# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/agent-domain/src/nexus_agent/run_account.py
# Responsibility:   Implements run_account.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-10
# License:          see the LICENSE file or https://www.danaco-group.pl

"""Konto przebiegu w procesie narzędzi: zmienna `DANACO_NEXUS_2_OWNER_ID` jest obowiązkowa."""

from __future__ import annotations

import os
import uuid

#: Stała zawiera nazwę zmiennej z kontem przebiegu (UUID); ustawia ją runner przy starcie narzędzi.
ACCOUNT_VARIABLE = "DANACO_NEXUS_2_OWNER_ID"


class MissingRunAccount(RuntimeError):
    """Wyjątek oznacza proces narzędzi uruchomiony bez poprawnego konta przebiegu."""


def run_account(variable: str = ACCOUNT_VARIABLE) -> uuid.UUID:
    """Funkcja zwraca konto przebiegu ze zmiennej środowiska; brak albo błędna wartość to odmowa.

    Narzędzia pracują w przestrzeni konta (pliki, poczta, baza wiedzy). Zastępcze konto
    administratora przy braku zmiennej dawałoby przebiegowi dane administratora instalacji.
    """
    text = os.environ.get(variable, "").strip()
    try:
        return uuid.UUID(text)
    except ValueError as error:
        raise MissingRunAccount(f"brak poprawnej zmiennej {variable}") from error


# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
