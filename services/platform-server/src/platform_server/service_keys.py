# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/platform-server/src/platform_server/service_keys.py
# Responsibility:   Implements service_keys.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Klucz prywatny klienta usługi ES256 (`private_key_jwt`): generowanie bez wypisywania wartości."""

from __future__ import annotations

import shutil
import subprocess

from .secrets_write import BladSekretu

_PARAMETRY_KLUCZA = ("-algorithm", "EC", "-pkeyopt", "ec_paramgen_curve:P-256")


def _openssl() -> str:
    sciezka = shutil.which("openssl")
    if sciezka is None:
        raise BladSekretu("brak programu openssl")
    return sciezka


def _uruchom(argumenty: list[str], wejscie: str | None = None) -> str:
    wynik = subprocess.run(  # noqa: S603 - program i argumenty są stałe, wejście idzie przez stdin
        [_openssl(), *argumenty], input=wejscie, capture_output=True, text=True, check=False
    )
    if wynik.returncode != 0:
        raise BladSekretu("openssl nie wygenerował klucza")
    return wynik.stdout


def generuj_klucz_es256() -> tuple[str, str]:
    """Para (klucz prywatny PEM, klucz publiczny PEM); prywatny trafia tylko do pliku sekretu."""
    prywatny = _uruchom(["genpkey", *_PARAMETRY_KLUCZA])
    publiczny = _uruchom(["pkey", "-pubout"], prywatny)
    return prywatny, publiczny

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
