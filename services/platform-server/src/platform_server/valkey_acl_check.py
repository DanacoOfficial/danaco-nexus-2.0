# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/platform-server/src/platform_server/valkey_acl_check.py
# Responsibility:   Implements valkey_acl_check.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Kontrola `valkey acl`: plik użytkowników, prawa gniazda i odmowa połączenia bez
uwierzytelnienia."""

from __future__ import annotations

import os
import stat
from typing import Any

from .valkey_client import BladOdpowiedzi, wyslij
from .valkey_users import (
    UZYTKOWNIK_ADMINISTRATORA,
    UzytkownikValkey,
    skrot_poprawny,
    uzytkownicy,
    wpisy_acl,
)

NAJSZERSZE_PRAWA_GNIAZDA = 0o770
_KLUCZE_BEZ_OGRANICZENIA = {"allkeys", "~*"}
_KANALY_BEZ_OGRANICZENIA = {"allchannels", "&*"}


def _wspolne(nazwa: str, reguly: list[str]) -> list[str]:
    problemy = []
    if "on" not in reguly:
        problemy.append(f"{nazwa}: użytkownik wyłączony")
    skroty = [r for r in reguly if r.startswith("#")]
    if len(skroty) != 1 or not skrot_poprawny(skroty[0]):
        problemy.append(f"{nazwa}: oczekiwano jednego skrótu hasła SHA-256")
    if "nopass" in reguly or any(r.startswith(">") for r in reguly):
        problemy.append(f"{nazwa}: użytkownik bez hasła albo z hasłem jawnym")
    if _KLUCZE_BEZ_OGRANICZENIA & set(reguly):
        problemy.append(f"{nazwa}: użytkownik bez ograniczenia kluczy")
    if _KANALY_BEZ_OGRANICZENIA & set(reguly):
        problemy.append(f"{nazwa}: użytkownik bez ograniczenia kanałów")
    return problemy


def _polecenia_skladnika(nazwa: str, reguly: list[str]) -> list[str]:
    try:
        po_wszystkich = reguly.index("-@dangerous") > reguly.index("+@all") and (
            reguly.index("-@admin") > reguly.index("+@all")
        )
    except ValueError:
        po_wszystkich = False
    if not po_wszystkich:
        return [f"{nazwa}: polecenia bez wyłączenia grup admin i dangerous po +@all"]
    return []


def _kontrola_uzytkownika(uzytkownik: UzytkownikValkey, reguly: list[str]) -> list[str]:
    problemy = _wspolne(uzytkownik.nazwa, reguly)
    klucze = [r for r in reguly if r.startswith("~")]
    kanaly = [r for r in reguly if r.startswith("&")]
    if klucze != [f"~{uzytkownik.wzorzec_kluczy}"]:
        problemy.append(f"{uzytkownik.nazwa}: klucze inne niż {uzytkownik.wzorzec_kluczy}")
    if kanaly != [f"&{uzytkownik.wzorzec_kanalow}"]:
        problemy.append(f"{uzytkownik.nazwa}: kanały inne niż {uzytkownik.wzorzec_kanalow}")
    return problemy + _polecenia_skladnika(uzytkownik.nazwa, reguly)


def _kontrola_administratora(reguly: list[str]) -> list[str]:
    problemy = _wspolne(UZYTKOWNIK_ADMINISTRATORA, reguly)
    if any(r.startswith(("~", "&")) for r in reguly):
        problemy.append(
            f"{UZYTKOWNIK_ADMINISTRATORA}: administrator nie może mieć kluczy ani kanałów"
        )
    return problemy


def kontrola_pliku(tekst: str, rejestr: list[dict[str, Any]], instancja: str) -> list[str]:
    """Problemy w treści `users.acl`; pusta lista oznacza zgodność z rejestrem i regułami."""
    wpisy = dict(wpisy_acl(tekst))
    problemy = []
    if "off" not in wpisy.get("default", []):
        problemy.append("default: użytkownik domyślny musi być wyłączony (`user default off`)")
    if UZYTKOWNIK_ADMINISTRATORA not in wpisy:
        problemy.append(f"brak użytkownika {UZYTKOWNIK_ADMINISTRATORA}")
    else:
        problemy += _kontrola_administratora(wpisy[UZYTKOWNIK_ADMINISTRATORA])
    oczekiwani = uzytkownicy(rejestr, instancja)
    for uzytkownik in oczekiwani:
        if uzytkownik.nazwa not in wpisy:
            problemy.append(f"{uzytkownik.nazwa}: brak użytkownika z rejestru")
        else:
            problemy += _kontrola_uzytkownika(uzytkownik, wpisy[uzytkownik.nazwa])
    dozwoleni = {"default", UZYTKOWNIK_ADMINISTRATORA, *(u.nazwa for u in oczekiwani)}
    problemy += [f"{nazwa}: użytkownik spoza rejestru" for nazwa in sorted(set(wpisy) - dozwoleni)]
    return problemy


def kontrola_gniazda(gniazdo: str) -> list[str]:
    """Funkcja sprawdza prawa gniazda (najwyżej 0770) i odpowiedź `NOAUTH` na `PING` bez
    uwierzytelnienia."""
    try:
        tryb = stat.S_IMODE(os.stat(gniazdo).st_mode)
    except OSError as blad:
        return [f"{gniazdo}: {blad.strerror}"]
    problemy = []
    if tryb & ~NAJSZERSZE_PRAWA_GNIAZDA:
        problemy.append(f"{gniazdo}: prawa {tryb:04o} szersze niż {NAJSZERSZE_PRAWA_GNIAZDA:04o}")
    try:
        (odpowiedz,) = wyslij(gniazdo, [("PING",)])
    except (OSError, ConnectionError) as blad:
        return problemy + [f"{gniazdo}: brak połączenia ({blad})"]
    if not (isinstance(odpowiedz, BladOdpowiedzi) and odpowiedz.zaczyna("NOAUTH")):
        problemy.append(f"{gniazdo}: PING bez uwierzytelnienia nie dał NOAUTH")
    return problemy

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
