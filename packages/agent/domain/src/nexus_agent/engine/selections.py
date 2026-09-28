"""Zaznaczenie obiektu myszką przez człowieka: prośba agenta i odpowiedź z okna rozmowy.

Właściciel 28 września 2026: obiekt do wycięcia wskazuje człowiek, a nie agent. Agent
pokazuje zdjęcie albo pierwszą klatkę filmu i prosi „kliknij, co wyciąć”; człowiek klika
obiekt, obszary do pominięcia albo rysuje ramkę, a współrzędne wracają do agenta, który
uruchamia ``sam3`` przez ``run_program``.

Prośba i odpowiedź to pliki JSON w ``<data_dir>/zaznaczenia`` — piszą je dwa procesy
(serwer narzędzi agenta i API okna), które dzielą katalog danych, a nie połączenie z bazą.
Odpowiedź przyjmuje wyłącznie konto, do którego należy prośba.
"""

from __future__ import annotations

import json
import os
import tempfile
import time
import uuid
from pathlib import Path
from typing import Any

#: Jak długo prośba czeka na człowieka, zanim agent dostanie „brak odpowiedzi”.
DOMYSLNY_CZAS_S = 600
#: Najwięcej punktów jednego rodzaju — więcej nie poprawia maski, a zapycha polecenie.
MAX_PUNKTOW = 40


class BladZaznaczenia(Exception):
    """Prośba nie istnieje, należy do innego konta albo odpowiedź jest niepoprawna."""


def katalog(data_dir: Path) -> Path:
    sciezka = data_dir / "zaznaczenia"
    sciezka.mkdir(parents=True, exist_ok=True)
    return sciezka


def _zapisz(cel: Path, dane: dict[str, Any]) -> None:
    uchwyt, tymczasowy = tempfile.mkstemp(dir=cel.parent, prefix=".", suffix=".json")
    with os.fdopen(uchwyt, "w", encoding="utf-8") as plik:
        json.dump(dane, plik, ensure_ascii=False)
    os.replace(tymczasowy, cel)


def _czytaj(sciezka: Path) -> dict[str, Any] | None:
    try:
        dane = json.loads(sciezka.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    return dane if isinstance(dane, dict) else None


def utworz(data_dir: Path, **pola: Any) -> dict[str, Any]:
    """Nowa prośba o zaznaczenie; zwraca ją razem z identyfikatorem."""
    prosba = {"id": uuid.uuid4().hex, "utworzono": time.time(), **pola}
    _zapisz(katalog(data_dir) / f"{prosba['id']}.prosba.json", prosba)
    return prosba


def prosba(data_dir: Path, identyfikator: str) -> dict[str, Any]:
    if not identyfikator.isalnum() or len(identyfikator) > 64:
        raise BladZaznaczenia("Nie ma takiej prośby o zaznaczenie.")
    dane = _czytaj(katalog(data_dir) / f"{identyfikator}.prosba.json")
    if dane is None:
        raise BladZaznaczenia("Nie ma takiej prośby o zaznaczenie.")
    return dane


def _punkty(wartosc: Any, szerokosc: int, wysokosc: int, nazwa: str) -> list[list[int]]:
    if not isinstance(wartosc, list) or len(wartosc) > MAX_PUNKTOW:
        raise BladZaznaczenia(f"{nazwa}: najwyżej {MAX_PUNKTOW} punktów.")
    wynik = []
    for punkt in wartosc:
        if not (isinstance(punkt, list | tuple) and len(punkt) == 2):
            raise BladZaznaczenia(f"{nazwa}: punkt to para [x, y].")
        x, y = (int(round(float(v))) for v in punkt)
        if not (0 <= x < szerokosc and 0 <= y < wysokosc):
            raise BladZaznaczenia(f"{nazwa}: punkt ({x}, {y}) leży poza obrazem {szerokosc}×{wysokosc}.")
        wynik.append([x, y])
    return wynik


def odpowiedz(
    data_dir: Path,
    identyfikator: str,
    wlasciciel: uuid.UUID,
    punkty: Any,
    pominiete: Any,
    ramka: Any,
    anuluj: bool = False,
) -> dict[str, Any]:
    """Zapisuje odpowiedź człowieka; współrzędne w pikselach oryginału, sprawdzone z wymiarami."""
    dane = prosba(data_dir, identyfikator)
    if str(dane.get("wlasciciel")) != str(wlasciciel):
        raise BladZaznaczenia("Nie ma takiej prośby o zaznaczenie.")
    if anuluj:
        wynik: dict[str, Any] = {"anulowano": True}
    else:
        szerokosc, wysokosc = int(dane["szerokosc"]), int(dane["wysokosc"])
        wynik = {
            "anulowano": False,
            "punkty": _punkty(punkty or [], szerokosc, wysokosc, "Obiekt"),
            "pominiete": _punkty(pominiete or [], szerokosc, wysokosc, "Pominięte"),
            "ramka": None,
        }
        if ramka:
            if not (isinstance(ramka, list | tuple) and len(ramka) == 4):
                raise BladZaznaczenia("Ramka to cztery liczby: x0, y0, x1, y1.")
            x0, y0, x1, y1 = (int(round(float(v))) for v in ramka)
            x0, x1 = sorted((max(0, min(x0, szerokosc - 1)), max(0, min(x1, szerokosc - 1))))
            y0, y1 = sorted((max(0, min(y0, wysokosc - 1)), max(0, min(y1, wysokosc - 1))))
            if x1 - x0 < 2 or y1 - y0 < 2:
                raise BladZaznaczenia("Ramka jest za mała.")
            wynik["ramka"] = [x0, y0, x1, y1]
        if not (wynik["punkty"] or wynik["ramka"]):
            raise BladZaznaczenia("Kliknij obiekt albo narysuj wokół niego ramkę.")
    _zapisz(katalog(data_dir) / f"{identyfikator}.odpowiedz.json", {**wynik, "czas": time.time()})
    return wynik


def czekaj(data_dir: Path, identyfikator: str, anulowane: Any, limit_s: float) -> dict[str, Any] | None:
    """Czeka na odpowiedź; ``None`` po czasie. ``anulowane()`` przerywa czekanie (zatrzymanie zadania)."""
    sciezka = katalog(data_dir) / f"{identyfikator}.odpowiedz.json"
    termin = time.monotonic() + limit_s
    while time.monotonic() < termin:
        dane = _czytaj(sciezka)
        if dane is not None:
            return dane
        if anulowane():
            return None
        time.sleep(0.5)
    return None
