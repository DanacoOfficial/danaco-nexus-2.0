"""Pliki usług (PostgreSQL, Valkey, Qdrant, chmura) z szablonów i wartości serwera.

PostgreSQL, Valkey i Qdrant nie rozwijają zmiennych w swoich plikach, więc niepełny wynik nie może
powstać: symbol bez wartości albo ``{{`` bez poprawnego symbolu kończy pracę błędem bez zapisu.
Symbol to ``{{NAZWA}}`` z wielkich liter, cyfr i podkreślnika.
"""

from __future__ import annotations

import re
from collections.abc import Mapping
from pathlib import Path

from .bledy import BladSzablonu
from .pliki import czytaj, roznica, zapisz_atomowo
from .wartosci import NAZWA

_SYMBOL = re.compile(r"\{\{(" + NAZWA + r")\}\}")


def renderuj(tekst: str, wartosci: Mapping[str, str]) -> str:
    brakujace: set[str] = set()
    for poczatek in re.finditer(r"\{\{", tekst):
        symbol = _SYMBOL.match(tekst, poczatek.start())
        if symbol is None:
            wiersz = tekst.count("\n", 0, poczatek.start()) + 1
            raise BladSzablonu(f"wiersz {wiersz}: „{{{{” bez poprawnego symbolu {{{{NAZWA}}}}")
        if symbol.group(1) not in wartosci:
            brakujace.add(symbol.group(1))
    if brakujace:
        raise BladSzablonu("brak wartości: " + ", ".join(sorted(brakujace)))
    return _SYMBOL.sub(lambda symbol: wartosci[symbol.group(1)], tekst)


def zapisz(cel: Path, tekst: str, tryb: int | None) -> None:
    """Zapis atomowy; bez ``tryb`` zostają prawa istniejącego pliku albo 0644."""
    if tryb is None:
        tryb = cel.stat().st_mode & 0o7777 if cel.exists() else 0o644
    zapisz_atomowo(cel, tekst, tryb)


def porownaj(szablon: Path, wynik: Path, tekst: str) -> list[str]:
    """Wiersze różnicy między plikiem wynikowym a renderem; pusta lista oznacza zgodność."""
    if not wynik.exists():
        return [f"{wynik}: brak pliku\n"]
    return list(roznica(czytaj(wynik), tekst, str(wynik), str(szablon)))
