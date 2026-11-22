# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
"""Ścieżki klastra produkcji Nexusa 2.0: dane, konfiguracja i gniazda leżą pod katalogami 2.0."""

from __future__ import annotations

from paths import wiersze, zapis

PRODUKCJA = "/danaco-nexus/danaco-projects/danaco-nexus-2.0/environments/production/nexus-home"


def test_konfiguracja_klastra_produkcji_lezy_w_konfiguracji_produkcji_2_0() -> None:
    jednostka = "\n".join(wiersze("danaco-nexus-2-postgres-production.service"))
    assert f"hba_file={PRODUKCJA}/config/postgres/pg_hba.conf" in jednostka
    assert f"ident_file={PRODUKCJA}/config/postgres/pg_ident.conf" in jednostka
    assert f"Environment=PGDATA={PRODUKCJA}/data/postgres" in jednostka


def test_klaster_produkcji_zapisuje_tylko_w_danych_i_gniazdach_produkcji() -> None:
    jednostka = "\n".join(wiersze("danaco-nexus-2-postgres-production.service"))
    assert zapis(jednostka) == {
        f"{PRODUKCJA}/data/postgres",
        "/run/danaco-nexus-sockets/production",
    }
