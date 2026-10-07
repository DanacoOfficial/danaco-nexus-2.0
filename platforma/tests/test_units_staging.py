"""Klaster PostgreSQL usług wspólnych z drugim katalogiem gniazd dla oddzielonego przedsionka."""

from __future__ import annotations

from paths import SZABLONY, wartosci_ns341156, zapis
from services.units import renderuj, renderuj_katalog

PRODUKCJA = "/danaco-projects/danaco-nexus-1.0/nexus/produkcja"
ODDZIELONE = {"GNIAZDA_WSPOLNE": "/run/danaco-nexus-gniazda"}


def _jednostki_oddzielone() -> dict[str, str]:
    return renderuj_katalog(SZABLONY, {**wartosci_ns341156(), **ODDZIELONE}, None)


def test_postgres_dostaje_katalog_gniazd_przedsionka_bez_ryzyka_dla_produkcji() -> None:
    postgres = _jednostki_oddzielone()["danaco-nexus-postgres.service"]
    assert f"unix_socket_directories={PRODUKCJA}/dane/run,/run/danaco-nexus-gniazda" in postgres
    # Z „-”: brak katalogu gniazd przedsionka nie może zatrzymać bazy produkcji.
    assert "-/run/danaco-nexus-gniazda" in zapis(postgres)


def test_przed_oddzieleniem_postgres_ma_jeden_katalog_gniazd() -> None:
    wartosci = wartosci_ns341156()
    assert wartosci["GNIAZDA_WSPOLNE"] == ""
    szablon = (SZABLONY / "danaco-nexus-postgres.service.template").read_text(encoding="utf-8")
    jednostka = renderuj(szablon, wartosci)
    assert (
        "danaco-nexus-gniazda" not in jednostka and jednostka.count("unix_socket_directories=") == 1
    )
