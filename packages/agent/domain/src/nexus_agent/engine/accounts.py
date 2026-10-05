"""Konta Claude, na których pracuje CLI, i przełączanie między nimi.

Tokeny OAuth kont leżą w profilu CLI, po jednym w pliku: ``<profil>/oauth-tokeny/<nazwa>``
(np. ``konto-1``, ``konto-2``). Kolejność kont to kolejność nazw (``konto-2`` przed
``konto-10``). Profil bez katalogu kont pracuje na jednym tokenie ``<profil>/oauth-token``,
jak dotąd.

Konto, które zgłosiło limit użycia albo błąd logowania, odpoczywa: przez ``PRZERWA_LIMIT_S``
(albo do chwili odnowienia limitu, gdy CLI ją podał) i ``PRZERWA_LOGOWANIE_S``. Wybór
bierze pierwsze konto bez przerwy; gdy odpoczywają wszystkie — to, które wróci najwcześniej.
Stan przerw żyje w procesie roboczym: po restarcie konto zostaje sprawdzone od nowa,
a pierwszy błąd znów je odsunie.

Sesje CLI (``projects/``) leżą w profilu, nie przy koncie, więc przebieg przeniesiony na
inne konto wznawia tę samą sesję z pełnym kontekstem.
"""

from __future__ import annotations

import re
import threading
import time
from dataclasses import dataclass
from pathlib import Path

KATALOG_KONT = "oauth-tokeny"
PLIK_TOKENU = "oauth-token"
WZOR_TOKENU = re.compile(r"sk-ant-oat01-[A-Za-z0-9_-]{60,}")
PRZERWA_LIMIT_S = 30 * 60
PRZERWA_LOGOWANIE_S = 6 * 60 * 60
#: Najdłuższa przerwa po limicie z podaną chwilą odnowienia (limit tygodniowy).
PRZERWA_LIMIT_MAX_S = 7 * 24 * 60 * 60

LIMIT_PATTERNS = ("session limit", "usage limit", "weekly limit", "rate limit", '"api_error_status":429')
AUTH_PATTERNS = (
    "could not be refreshed",
    "failed to authenticate",
    "invalid api key",
    "not logged in",
    "/login",
)

LIMIT = "limit"
LOGOWANIE = "logowanie"


@dataclass(frozen=True)
class Konto:
    """Jedno konto Claude: nazwa pliku z tokenem i sam token."""

    nazwa: str
    token: str


_zamek = threading.Lock()
#: (profil, nazwa konta) → chwila (``time.time()``), do której konto odpoczywa.
_przerwy: dict[tuple[str, str], float] = {}


def _klucz_sortowania(nazwa: str) -> list[int | str]:
    return [int(czesc) if czesc.isdigit() else czesc for czesc in re.split(r"(\d+)", nazwa)]


def _czytaj(plik: Path) -> str:
    try:
        return "".join(plik.read_text(encoding="utf-8").split())
    except OSError:
        return ""


def konta(profil: Path) -> list[Konto]:
    """Konta profilu w kolejności użycia (puste pliki pominięte)."""
    katalog = profil / KATALOG_KONT
    wynik: list[Konto] = []
    try:
        pliki = sorted(
            (p for p in katalog.iterdir() if p.is_file() and not p.name.startswith(".")),
            key=lambda p: _klucz_sortowania(p.name),
        )
    except OSError:
        pliki = []
    for plik in pliki:
        token = _czytaj(plik)
        if token:
            wynik.append(Konto(plik.name, token))
    if wynik:
        return wynik
    token = _czytaj(profil / PLIK_TOKENU)
    return [Konto(PLIK_TOKENU, token)] if token else []


def _klucz(profil: Path, nazwa: str) -> tuple[str, str]:
    return (str(profil.resolve()), nazwa)


def przerwa_do(profil: Path, nazwa: str) -> float:
    """Chwila końca przerwy konta (0, gdy konto jest dostępne)."""
    with _zamek:
        koniec = _przerwy.get(_klucz(profil, nazwa), 0.0)
    return koniec if koniec > time.time() else 0.0


def wybierz(
    profil: Path, pomin: set[str] | frozenset[str] = frozenset(), preferowane: str | None = None
) -> Konto | None:
    """Konto do pracy: ``preferowane``, gdy dostępne; inaczej pierwsze bez przerwy, a gdy
    odpoczywają wszystkie — najwcześniej wracające.

    ``preferowane`` to konto, na którym rozmowa pracowała dotąd (przyklejanie: cache promptu
    jest w obrębie konta, więc przeniesienie rozmowy kosztuje pełny odczyt historii). Nie wygrywa,
    gdy odpoczywa po limicie albo błędzie logowania. ``pomin`` to konta już wypróbowane w tym
    przebiegu; ``None``, gdy nie zostało żadne.
    """
    kandydaci = [konto for konto in konta(profil) if konto.nazwa not in pomin]
    if not kandydaci:
        return None
    if preferowane:
        wybrane = next((konto for konto in kandydaci if konto.nazwa == preferowane), None)
        if wybrane is not None and not przerwa_do(profil, wybrane.nazwa):
            return wybrane
    przerwy = {konto.nazwa: przerwa_do(profil, konto.nazwa) for konto in kandydaci}
    wolne = [konto for konto in kandydaci if not przerwy[konto.nazwa]]
    if wolne:
        return wolne[0]
    return min(kandydaci, key=lambda konto: przerwy[konto.nazwa])


def odsun(profil: Path, nazwa: str, rodzaj: str, do_chwili: float | None = None) -> float:
    """Daje kontu przerwę po błędzie ``rodzaj``; zwraca chwilę jej końca."""
    teraz = time.time()
    if rodzaj == LIMIT and do_chwili and teraz < do_chwili <= teraz + PRZERWA_LIMIT_MAX_S:
        koniec = do_chwili
    else:
        koniec = teraz + (PRZERWA_LOGOWANIE_S if rodzaj == LOGOWANIE else PRZERWA_LIMIT_S)
    with _zamek:
        _przerwy[_klucz(profil, nazwa)] = max(koniec, _przerwy.get(_klucz(profil, nazwa), 0.0))
    return koniec


def wyczysc_przerwy() -> None:
    """Zapomina wszystkie przerwy (testy)."""
    with _zamek:
        _przerwy.clear()


def rodzaj_bledu(tekst: str) -> str | None:
    """``LIMIT`` albo ``LOGOWANIE``, gdy błąd dotyczy konta, a nie zadania; inaczej ``None``."""
    maly = tekst.lower()
    if any(wzor in maly for wzor in LIMIT_PATTERNS):
        return LIMIT
    if any(wzor in maly for wzor in AUTH_PATTERNS):
        return LOGOWANIE
    return None
