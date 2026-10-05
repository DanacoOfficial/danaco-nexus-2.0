"""Sprzątanie rejestru: usuwa wersje, których nic nie wskazuje, przez kosz serwera."""

from __future__ import annotations

import json
import os
import subprocess
from collections.abc import Callable, Iterable
from contextlib import ExitStack
from pathlib import Path

from .bledy import BladIntegralnosci, BladWydania
from .blokada import pod_blokada
from .dowiazania import nazwa_wersji
from .magazyn import Magazyn
from .wersje import lista_wersji, wskazania_kanalow

ZMIENNA_POLECENIA_USUWANIA = "NEXUS_KOSZ_RM"
POLECENIE_USUWANIA_DOMYSLNE = "/danaco/programy/bin/rm"
NAJNOWSZYCH_DOMYSLNIE = 20


def wersje_z_zamka(zamek: Path, identyfikator: str) -> set[str]:
    """Wersja składnika przypięta w `components.lock.json` ekosystemu."""
    try:
        wpis = json.loads(zamek.read_text(encoding="utf-8")).get("components", {})
    except json.JSONDecodeError as blad:
        raise BladIntegralnosci(f"{zamek}: zamek nie jest poprawnym JSON ({blad}).") from blad
    wersja = (wpis.get(identyfikator) or {}).get("version")
    return {wersja} if wersja else set()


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
    najnowszych: int = NAJNOWSZYCH_DOMYSLNIE,
) -> list[str]:
    """Zwraca wersje do usunięcia; bez `wykonaj` niczego nie rusza.

    Plan i usuwanie biegną pod blokadami kanałów, więc promocja nie wskaże wersji
    w chwili, gdy sprzątanie ją kasuje.
    """
    dowiazania = list(dowiazania_srodowisk)
    zamki_lista = list(zamki)
    with ExitStack() as stos:
        for sciezka in sorted({magazyn.sciezka_blokady(k) for k in magazyn.kanaly_dozwolone}):
            stos.enter_context(pod_blokada(sciezka))
        chronione = wersje_chronione(
            magazyn, dowiazania_srodowisk=dowiazania, zamki=zamki_lista, najnowszych=najnowszych
        )
        do_usuniecia = [w for w in lista_wersji(magazyn.wersje) if w not in chronione]
        if wykonaj:
            for wersja in do_usuniecia:
                usun(magazyn.wersje / wersja)
    return do_usuniecia
