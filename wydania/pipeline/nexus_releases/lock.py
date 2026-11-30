# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
"""Blokada kanału na cały przebieg operacji: przestawienie, próby i cofnięcie."""

from __future__ import annotations

import fcntl
import os
import time
from collections.abc import Iterator, Mapping
from contextlib import contextmanager
from pathlib import Path
from types import TracebackType
from typing import Self

from .errors import BladUzycia, BlokadaZajeta

ZMIENNA_CZEKANIA = "NEXUS_PROMOTION_WAIT_S"
CZEKANIE_DOMYSLNE_S = 900.0
_KROK_SONDOWANIA_S = 0.05


def czas_oczekiwania(srodowisko: Mapping[str, str] | None = None) -> float:
    """Limit oczekiwania na blokadę w sekundach, ze zmiennej NEXUS_PROMOTION_WAIT_S."""
    wartosc = (os.environ if srodowisko is None else srodowisko).get(ZMIENNA_CZEKANIA)
    if wartosc is None or wartosc == "":
        return CZEKANIE_DOMYSLNE_S
    try:
        sekundy = float(wartosc)
    except ValueError:
        raise BladUzycia(f"{ZMIENNA_CZEKANIA} musi być liczbą sekund, jest: {wartosc!r}") from None
    if sekundy < 0:
        raise BladUzycia(f"{ZMIENNA_CZEKANIA} nie może być ujemne: {wartosc}")
    return sekundy


class Blokada:
    """Wyłączna blokada pliku (flock) z ograniczonym czasem oczekiwania."""

    def __init__(self, sciezka: Path, czekaj_s: float | None = None) -> None:
        self.sciezka = sciezka
        self.czekaj_s = czas_oczekiwania() if czekaj_s is None else czekaj_s
        self._deskryptor: int | None = None

    @property
    def trzymana(self) -> bool:
        return self._deskryptor is not None

    def zajmij(self) -> None:
        if self.trzymana:
            raise BladUzycia(f"Blokada {self.sciezka} jest już zajęta przez ten przebieg.")
        self.sciezka.parent.mkdir(parents=True, exist_ok=True)
        deskryptor = os.open(self.sciezka, os.O_RDWR | os.O_CREAT, 0o660)
        koniec = time.monotonic() + self.czekaj_s
        while True:
            try:
                fcntl.flock(deskryptor, fcntl.LOCK_EX | fcntl.LOCK_NB)
                break
            except BlockingIOError:
                if time.monotonic() >= koniec:
                    os.close(deskryptor)
                    raise BlokadaZajeta(
                        f"Blokada {self.sciezka} zajęta dłużej niż {self.czekaj_s:g} s."
                    ) from None
                time.sleep(_KROK_SONDOWANIA_S)
        self._deskryptor = deskryptor

    def zwolnij(self) -> None:
        if self._deskryptor is not None:
            os.close(self._deskryptor)
            self._deskryptor = None

    def __enter__(self) -> Self:
        self.zajmij()
        return self

    def __exit__(
        self,
        typ: type[BaseException] | None,
        wartosc: BaseException | None,
        slad: TracebackType | None,
    ) -> None:
        self.zwolnij()


@contextmanager
def pod_blokada(
    sciezka: Path, czekaj_s: float | None = None, dziedziczona: Blokada | None = None
) -> Iterator[Blokada]:
    """Zajmuje blokadę albo przejmuje już trzymaną przez wywołującego (cofnięcie automatyczne).

    Druga blokada tego samego pliku z tego samego procesu zakleszczyłaby się na pierwszej,
    dlatego operacja wywołana w trakcie promocji dostaje jej blokadę, zamiast brać własną.
    """
    if dziedziczona is None:
        with Blokada(sciezka, czekaj_s) as wlasna:
            yield wlasna
        return
    if not dziedziczona.trzymana or dziedziczona.sciezka != sciezka:
        raise BladUzycia(f"Przekazana blokada nie trzyma {sciezka}.")
    yield dziedziczona
