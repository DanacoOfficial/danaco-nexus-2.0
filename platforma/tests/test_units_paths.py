"""Ścieżki klastra produkcji Nexusa 2.0: dane, konfiguracja i gniazda leżą pod katalogami 2.0."""

from __future__ import annotations

from paths import wiersze, zapis

PRODUKCJA = "/danaco-projects/danaco-nexus-2.0/nexus-home/produkcja"


def test_konfiguracja_klastra_produkcji_lezy_w_konfiguracji_produkcji_2_0() -> None:
    jednostka = "\n".join(wiersze("danaco-nexus-2-postgres-production.service"))
    assert f"hba_file={PRODUKCJA}/konfiguracja/postgres/pg_hba.conf" in jednostka
    assert f"ident_file={PRODUKCJA}/konfiguracja/postgres/pg_ident.conf" in jednostka
    assert f"Environment=PGDATA={PRODUKCJA}/dane/postgres" in jednostka


def test_klaster_produkcji_zapisuje_tylko_w_danych_i_gniazdach_produkcji() -> None:
    jednostka = "\n".join(wiersze("danaco-nexus-2-postgres-production.service"))
    assert zapis(jednostka) == {
        f"{PRODUKCJA}/dane/postgres",
        "/run/danaco-nexus-sockets/production",
    }
