"""Ścieżki jednostek usług wspólnych serwera ns341156: konfiguracja usług i target."""

from __future__ import annotations

from paths import jednostki_ns341156, uslugi_ns341156, wiersze

PRODUKCJA = "/danaco-projects/danaco-nexus-1.0/nexus/produkcja"


def test_konfiguracje_uslug_leza_w_konfiguracji_produkcji() -> None:
    konfiguracja = f"{PRODUKCJA}/konfiguracja"
    postgres = jednostki_ns341156()["danaco-nexus-postgres.service"]
    assert f"hba_file={konfiguracja}/postgres/pg_hba.conf" in postgres
    # Mapa pg_ident dla roli aplikacji bez superużytkownika.
    assert f"ident_file={konfiguracja}/postgres/pg_ident.conf" in postgres
    assert (
        f"valkey-server {konfiguracja}/valkey/valkey.conf"
        in jednostki_ns341156()["danaco-nexus-valkey.service"]
    )
    assert (
        f"--config-path {konfiguracja}/qdrant/config.yaml"
        in jednostki_ns341156()["danaco-nexus-qdrant.service"]
    )
    # Qdrant dostaje klucz API z pliku środowiska (bez pliku nie wstaje).
    assert f"EnvironmentFile={konfiguracja}/qdrant.env" in wiersze("danaco-nexus-qdrant.service")


def test_target_uruchamia_kazda_usluge_ktora_sie_do_niego_instaluje() -> None:
    target = jednostki_ns341156()["danaco-nexus.target"]
    chciane = {
        j for w in target.splitlines() if w.startswith("Wants=") for j in w.split("=", 1)[1].split()
    }
    do_targetu = {
        n for n, t in uslugi_ns341156().items() if "WantedBy=danaco-nexus.target" in t.splitlines()
    }
    assert do_targetu and do_targetu <= chciane
