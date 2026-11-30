# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
"""Sprzątanie rejestru: usuwa wersje, których nic nie wskazuje, przez kosz serwera."""

from __future__ import annotations

import json
import os
import subprocess
from collections.abc import Callable, Iterable
from contextlib import ExitStack
from pathlib import Path

from .errors import BladIntegralnosci, BladWydania
from .lock import pod_blokada
from .release_integrity import NAZWA_ZAMKA
from .storage import Magazyn
from .symlinks import nazwa_wersji
from .versions import lista_wersji, wskazania_kanalow

ZMIENNA_POLECENIA_USUWANIA = "NEXUS_TRASH_RM"
POLECENIE_USUWANIA_DOMYSLNE = "/danaco-nexus/danaco-programs/bin/rm"
NAJNOWSZYCH_DOMYSLNIE = 20


def wersje_z_zamka(zamek: Path, identyfikator: str) -> set[str]:
    """Wersja składnika przypięta w `components.lock.json` ekosystemu."""
    try:
        wpis = json.loads(zamek.read_text(encoding="utf-8")).get("components", {})
    except json.JSONDecodeError as blad:
        raise BladIntegralnosci(f"{zamek}: zamek nie jest poprawnym JSON ({blad}).") from blad
    wersja = (wpis.get(identyfikator) or {}).get("version")
    return {wersja} if wersja else set()


def zamki_okna_cofniecia(ekosystem: Magazyn, identyfikator: str) -> list[tuple[Path, str]]:
    """Zamki wersji ekosystemu, do których da się cofnąć: wskazane kanałem albo poprzednimi 1-5.

    Zamek, którego nie ma, to błąd: bez niego nie wiadomo, jakie wersje składnika chroni cofnięcie.
    """
    zamki = []
    for wersja in sorted(wskazania_kanalow(ekosystem)):
        zamek = ekosystem.wersje / wersja / NAZWA_ZAMKA
        if not zamek.is_file():
            raise BladIntegralnosci(
                f"Wersja ekosystemu {wersja} wskazana kanałem nie ma {NAZWA_ZAMKA}."
            )
        zamki.append((zamek, identyfikator))
    return zamki


def wersje_chronione(
    magazyn: Magazyn,
    *,
    dowiazania_srodowisk: Iterable[Path] = (),
    zamki: Iterable[tuple[Path, str]] = (),
    najnowszych: int = NAJNOWSZYCH_DOMYSLNIE,
) -> set[str]:
    """Wersje, których nie wolno usunąć: wskazane kanałem, środowiskiem, zamkiem albo najnowsze."""
    chronione = set(wskazania_kanalow(magazyn))
    chronione.update(
        wersja for wersja in map(nazwa_wersji, dowiazania_srodowisk) if wersja is not None
    )
    for zamek, identyfikator in zamki:
        chronione |= wersje_z_zamka(zamek, identyfikator)
    chronione.update(lista_wersji(magazyn.wersje)[-najnowszych:] if najnowszych > 0 else [])
    return chronione


def polecenie_usuwania() -> list[str]:
    return [os.environ.get(ZMIENNA_POLECENIA_USUWANIA, POLECENIE_USUWANIA_DOMYSLNE)]


def usun_wersje(sciezka: Path, polecenie: list[str] | None = None) -> None:
    """Usuwa wersję poleceniem kosza; utwardzoną (cudzą albo bez zapisu) przez `sudo -n`."""
    rm = polecenie or polecenie_usuwania()
    wlasna = sciezka.stat().st_uid == os.geteuid() and os.access(sciezka, os.W_OK)
    komenda = [*rm, "-rf", str(sciezka)] if wlasna else ["sudo", "-n", *rm, "-rf", str(sciezka)]
    # Wektor argumentów bez powłoki; ścieżka pochodzi z listy wersji rejestru.
    wynik = subprocess.run(komenda, capture_output=True, text=True, check=False)  # noqa: S603
    if wynik.returncode != 0:
        raise BladWydania(f"Nie udało się usunąć {sciezka}: {wynik.stderr.strip()}")


def sprzataj(
    magazyn: Magazyn,
    *,
    wykonaj: bool = False,
    usun: Callable[[Path], None] = usun_wersje,
    dowiazania_srodowisk: Iterable[Path] = (),
    zamki: Iterable[tuple[Path, str]] = (),
    okno_cofniecia: tuple[Magazyn, str] | None = None,
    najnowszych: int = NAJNOWSZYCH_DOMYSLNIE,
) -> list[str]:
    """Zwraca wersje do usunięcia; bez `wykonaj` niczego nie rusza.

    Plan i usuwanie biegną pod blokadami kanałów, więc promocja nie wskaże wersji
    w chwili, gdy sprzątanie ją kasuje. `okno_cofniecia` to magazyn ekosystemu i identyfikator
    składnika: wersje składnika przypięte w zamkach wersji ekosystemu z kanałów (z poprzednimi)
    zostają, a blokady kanałów ekosystemu są zajęte razem z blokadami składnika.
    """
    dowiazania = list(dowiazania_srodowisk)
    magazyny = [magazyn] + ([okno_cofniecia[0]] if okno_cofniecia else [])
    with ExitStack() as stos:
        blokady = {m.sciezka_blokady(k) for m in magazyny for k in m.kanaly_dozwolone}
        for sciezka in sorted(blokady):
            stos.enter_context(pod_blokada(sciezka))
        zamki_lista = [*zamki, *(zamki_okna_cofniecia(*okno_cofniecia) if okno_cofniecia else [])]
        chronione = wersje_chronione(
            magazyn, dowiazania_srodowisk=dowiazania, zamki=zamki_lista, najnowszych=najnowszych
        )
        do_usuniecia = [w for w in lista_wersji(magazyn.wersje) if w not in chronione]
        if wykonaj:
            for wersja in do_usuniecia:
                usun(magazyn.wersje / wersja)
    return do_usuniecia
