# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/platform-server/src/platform_server/valkey_client.py
# Responsibility:   Implements valkey_client.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Minimalny klient RESP2 przez gniazdo uniksowe: kontrola i przeładowanie ACL bez `valkey-cli`.

Hasło idzie wyłącznie gniazdem (polecenie AUTH), nigdy w argumentach procesu.
"""

from __future__ import annotations

import socket
from dataclasses import dataclass
from typing import IO

LIMIT_CZASU_S = 5.0


@dataclass(frozen=True)
class BladOdpowiedzi:
    """Pole zawiera odpowiedź błędu serwera, na przykład `NOAUTH …` albo `NOPERM …`."""

    tekst: str

    def zaczyna(self, kod: str) -> bool:
        return self.tekst.split(" ", 1)[0] == kod


Odpowiedz = str | int | bytes | None | BladOdpowiedzi | list["Odpowiedz"]


def _polecenie(argumenty: tuple[str, ...]) -> bytes:
    czesci = [f"*{len(argumenty)}\r\n".encode()]
    for argument in argumenty:
        surowy = argument.encode("utf-8")
        czesci += [f"${len(surowy)}\r\n".encode(), surowy, b"\r\n"]
    return b"".join(czesci)


def _wiersz(plik: IO[bytes]) -> bytes:
    wiersz = plik.readline()
    if not wiersz.endswith(b"\r\n"):
        raise ConnectionError("serwer zamknął połączenie w trakcie odpowiedzi")
    return wiersz[:-2]


def _odpowiedz(plik: IO[bytes]) -> Odpowiedz:
    wiersz = _wiersz(plik)
    rodzaj, reszta = wiersz[:1], wiersz[1:].decode("utf-8")
    if rodzaj == b"+":
        return reszta
    if rodzaj == b"-":
        return BladOdpowiedzi(reszta)
    if rodzaj == b":":
        return int(reszta)
    if rodzaj == b"$":
        dlugosc = int(reszta)
        if dlugosc < 0:
            return None
        tresc = plik.read(dlugosc + 2)
        return tresc[:-2]
    if rodzaj == b"*":
        return [_odpowiedz(plik) for _ in range(max(int(reszta), 0))]
    raise ConnectionError(f"nieznany rodzaj odpowiedzi: {rodzaj!r}")


def wyslij(gniazdo: str, polecenia: list[tuple[str, ...]]) -> list[Odpowiedz]:
    """Wysyła polecenia po kolei jednym połączeniem; zwraca odpowiedź na każde z nich."""
    with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as polaczenie:
        polaczenie.settimeout(LIMIT_CZASU_S)
        polaczenie.connect(gniazdo)
        with polaczenie.makefile("rwb") as plik:
            odpowiedzi: list[Odpowiedz] = []
            for polecenie in polecenia:
                plik.write(_polecenie(polecenie))
                plik.flush()
                odpowiedzi.append(_odpowiedz(plik))
            return odpowiedzi


def jako_uzytkownik(
    gniazdo: str, uzytkownik: str, haslo: str, polecenia: list[tuple[str, ...]]
) -> list[Odpowiedz]:
    """Polecenia po uwierzytelnieniu; nieudane AUTH zwraca jako pierwszy element."""
    odpowiedzi = wyslij(gniazdo, [("AUTH", uzytkownik, haslo), *polecenia])
    return odpowiedzi[1:] if odpowiedzi[0] == "OK" else odpowiedzi[:1]

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
