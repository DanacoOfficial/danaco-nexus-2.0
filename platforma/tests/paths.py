"""Ścieżki i wartości wspólne testów rejestru i rendererów."""

from __future__ import annotations

from functools import cache
from pathlib import Path

from services.units import renderuj_katalog
from services.values import wczytaj_wartosci

KORZEN = Path(__file__).resolve().parents[1]
WARTOSCI_NS341156 = KORZEN / "apps" / "server" / "values-ns341156.env"
SZABLONY = KORZEN / "apps" / "services" / "templates"
SZABLONY_KONFIGURACJI = SZABLONY / "configs"
WZORCE = Path(__file__).resolve().parent / "reference" / "ns341156"


@cache
def wartosci_ns341156() -> dict[str, str]:
    return wczytaj_wartosci(WARTOSCI_NS341156)


@cache
def jednostki_ns341156() -> dict[str, str]:
    """Wszystkie jednostki wyrenderowane z wartości ns341156, bez nagłówka o pochodzeniu."""
    return renderuj_katalog(SZABLONY, wartosci_ns341156(), None)


def uslugi_ns341156() -> dict[str, str]:
    """Jednostki `*.service` bez powiadomienia o awarii (jedynej usługi roota)."""
    return {
        nazwa: tekst
        for nazwa, tekst in jednostki_ns341156().items()
        if nazwa.endswith(".service") and nazwa != "danaco-powiadom@.service"
    }


def wiersze(nazwa: str) -> list[str]:
    return jednostki_ns341156()[nazwa].splitlines()


def zapis(jednostka: str) -> set[str]:
    """Ścieżki ze wszystkich wierszy ReadWritePaths= jednostki."""
    return {
        sciezka
        for wiersz in jednostka.splitlines()
        if wiersz.startswith("ReadWritePaths=")
        for sciezka in wiersz.removeprefix("ReadWritePaths=").split()
    }


def zaleznosci(jednostka: str) -> dict[str, set[str]]:
    """Jednostki z wierszy After=, Wants= i Requires= (wszystkie wystąpienia)."""
    wynik: dict[str, set[str]] = {"After": set(), "Wants": set(), "Requires": set()}
    for wiersz in jednostka.splitlines():
        klucz, _, wartosc = wiersz.partition("=")
        if klucz in wynik:
            wynik[klucz].update(wartosc.split())
    return wynik
