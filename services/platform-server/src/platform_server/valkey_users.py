# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/platform-server/src/platform_server/valkey_users.py
# Responsibility:   Implements valkey_users.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Plik `users.acl` instancji Valkey z rejestru składników.

Instancja `produkcja` obsługuje środowisko `produkcja`, instancja `przedsionki` — środowiska
`test` i `przedsionek` (platform.md 5.1.1, 5.4). Użytkownik `default` jest wyłączony,
każdy składnik ma własnego użytkownika z prefiksem kluczy i kanałów swojego środowiska, a hasło
trafia do pliku wyłącznie jako skrót SHA-256.
"""

from __future__ import annotations

import hashlib
import re
from collections.abc import Callable, Iterator
from dataclasses import dataclass
from typing import Any

from .errors import BladSzablonu

INSTANCJE: dict[str, tuple[str, ...]] = {
    "produkcja": ("produkcja",),
    "przedsionki": ("test", "przedsionek"),
}
# Słownik mapuje instancję na katalog środowiska z danymi i sekretami instancji (rozstrzygnięcie
# „Układ projektu i
# katalogów”).
KATALOG_INSTANCJI = {"produkcja": "production", "przedsionki": "staging"}
PREFIKS_KLUCZY = {"produkcja": "", "test": "test:", "przedsionek": "staging:"}
PREFIKS_KANALOW = {"produkcja": "", "test": "test.", "przedsionek": "staging."}
POLECENIA_SKLADNIKA = ("+@all", "-@admin", "-@dangerous")
# Administrator instancji nie widzi kluczy ani kanałów: służy tylko do `ACL LOAD` po rotacji haseł.
POLECENIA_ADMINISTRATORA = ("-@all", "+acl", "+ping", "+info")
UZYTKOWNIK_ADMINISTRATORA = "nexus_admin"
MINIMALNA_DLUGOSC_HASLA = 32
_HASH = re.compile(r"[0-9a-f]{64}")


@dataclass(frozen=True)
class UzytkownikValkey:
    nazwa: str
    srodowisko: str
    skladnik: str

    @property
    def wzorzec_kluczy(self) -> str:
        return f"{PREFIKS_KLUCZY[self.srodowisko]}{self.skladnik}:*"

    @property
    def wzorzec_kanalow(self) -> str:
        return f"{PREFIKS_KANALOW[self.srodowisko]}{self.skladnik}.*"


def uzytkownicy(rejestr: list[dict[str, Any]], instancja: str) -> list[UzytkownikValkey]:
    """Użytkownicy instancji w kolejności rejestru i środowisk; składniki bez Valkey są pomijane."""
    if instancja not in INSTANCJE:
        raise BladSzablonu(f"nieznana instancja Valkey: {instancja}")
    wynik: list[UzytkownikValkey] = []
    for skladnik in rejestr:
        for srodowisko in INSTANCJE[instancja]:
            wpis = skladnik["srodowiska"].get(srodowisko)
            if wpis and wpis.get("valkey"):
                wynik.append(UzytkownikValkey(wpis["valkey"], srodowisko, skladnik["id_kodu"]))
    nazwy = [u.nazwa for u in wynik]
    powtorzone = sorted({n for n in nazwy if nazwy.count(n) > 1})
    if powtorzone or UZYTKOWNIK_ADMINISTRATORA in nazwy:
        raise BladSzablonu(f"powtórzeni użytkownicy Valkey: {', '.join(powtorzone) or 'admin'}")
    return wynik


def skrot_hasla(haslo: str) -> str:
    if len(haslo) < MINIMALNA_DLUGOSC_HASLA:
        raise BladSzablonu(f"hasło Valkey ma mniej niż {MINIMALNA_DLUGOSC_HASLA} znaków")
    return hashlib.sha256(haslo.encode("utf-8")).hexdigest()


def _wiersz(nazwa: str, haslo: str, reguly: tuple[str, ...]) -> str:
    return " ".join(("user", nazwa, "on", f"#{skrot_hasla(haslo)}", *reguly))


def wiersz_skladnika(uzytkownik: UzytkownikValkey, haslo: str) -> str:
    reguly = (
        "resetkeys",
        f"~{uzytkownik.wzorzec_kluczy}",
        "resetchannels",
        f"&{uzytkownik.wzorzec_kanalow}",
        *POLECENIA_SKLADNIKA,
    )
    return _wiersz(uzytkownik.nazwa, haslo, reguly)


def wiersz_administratora(haslo: str) -> str:
    reguly = ("resetkeys", "resetchannels", *POLECENIA_ADMINISTRATORA)
    return _wiersz(UZYTKOWNIK_ADMINISTRATORA, haslo, reguly)


def renderuj_acl(
    rejestr: list[dict[str, Any]],
    instancja: str,
    haslo_skladnika: Callable[[UzytkownikValkey], str],
    haslo_administratora: str,
) -> str:
    """Treść `users.acl` (wyłącznie wiersze `user`); hasła podaje wywołujący, w wyniku są tylko ich
    skróty."""
    # Valkey nie dopuszcza komentarzy w pliku ACL: każdy wiersz musi zaczynać się od `user`.
    wiersze = ["user default off", wiersz_administratora(haslo_administratora)]
    wiersze += [wiersz_skladnika(u, haslo_skladnika(u)) for u in uzytkownicy(rejestr, instancja)]
    return "\n".join(wiersze) + "\n"


def wpisy_acl(tekst: str) -> Iterator[tuple[str, list[str]]]:
    """Pary (użytkownik, reguły) z wierszy `user …`; komentarze i puste wiersze są pomijane."""
    for wiersz in tekst.splitlines():
        czesci = wiersz.split()
        if len(czesci) >= 2 and czesci[0] == "user":
            yield czesci[1], czesci[2:]


def skrot_poprawny(regula: str) -> bool:
    return regula.startswith("#") and bool(_HASH.fullmatch(regula[1:]))

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
