"""Ścieżki i pliki jednostek serwera ns341156: katalogi zapisu, konfiguracja usług, chmura, kontrola i target."""

from __future__ import annotations

from sciezki import jednostki_ns341156, uslugi_ns341156, wartosci_ns341156, wiersze, zapis

PRODUKCJA = "/danaco/nexus/aplikacja/produkcja"
PRZEDSIONEK = "/danaco/nexus/aplikacja/przedsionek"


def test_api_i_worker_produkcji_pisza_tylko_w_katalogach_produkcji() -> None:
    for nazwa in ("danaco-nexus-api.service", "danaco-nexus-worker.service"):
        w = wiersze(nazwa)
        assert f"WorkingDirectory={PRODUKCJA}/biezaca/backend" in w, nazwa
        assert any(x.startswith(f"ExecStart={PRODUKCJA}/biezaca/.venv/bin/python -m ") for x in w)
        assert f"EnvironmentFile={PRODUKCJA}/konfiguracja/nexus.env" in w, nazwa
        assert f"EnvironmentFile={PRODUKCJA}/konfiguracja/produkcja.env" in w, nazwa
        assert zapis(uslugi_ns341156()[nazwa]) == {
            f"{PRODUKCJA}/dane",
            f"{PRODUKCJA}/logi",
            f"{PRODUKCJA}/uzytkownicy",
        }


def test_przedsionek_pisze_u_siebie_a_z_produkcji_dostaje_tylko_gniazda() -> None:
    wartosci = wartosci_ns341156()
    wlasne = {f"{PRZEDSIONEK}/dane", f"{PRZEDSIONEK}/logi"}
    for nazwa in ("danaco-nexus-przedsionek.service", "danaco-nexus-worker-przedsionek.service"):
        w = wiersze(nazwa)
        assert f"WorkingDirectory={PRZEDSIONEK}/wersja/backend" in w, nazwa
        assert any(x.startswith(f"ExecStart={PRZEDSIONEK}/wersja/.venv/bin/python -m ") for x in w)
        assert f"EnvironmentFile={PRZEDSIONEK}/konfiguracja/przedsionek.env" in w, nazwa
        assert f"Environment=HOME={PRZEDSIONEK}/dane" in w, nazwa
        pisze = zapis(uslugi_ns341156()[nazwa])
        assert wlasne <= pisze, nazwa
        assert pisze - wlasne <= {wartosci["PRZEDSIONEK_GNIAZDA"]}, nazwa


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


def test_chmura_produkcji_i_przedsionka_nie_dziela_katalogow() -> None:
    assert (
        f"--config {PRODUKCJA}/konfiguracja/chmura/Caddyfile"
        in jednostki_ns341156()["danaco-nexus-chmura.service"]
    )
    for nazwa in ("danaco-nexus-chmura.service", "danaco-nexus-chmura-cron.service"):
        assert f"{PRODUKCJA}/uzytkownicy/chmura" in zapis(uslugi_ns341156()[nazwa]), nazwa
    przedsionek = jednostki_ns341156()["danaco-nexus-chmura-przedsionek.service"]
    assert f"--config {PRZEDSIONEK}/konfiguracja/chmura/Caddyfile" in przedsionek
    for nazwa in (
        "danaco-nexus-chmura-przedsionek.service",
        "danaco-nexus-chmura-cron-przedsionek.service",
    ):
        assert zapis(uslugi_ns341156()[nazwa]) == {
            f"{PRZEDSIONEK}/dane/nextcloud",
            f"{PRZEDSIONEK}/dane/tmp",
        }
        assert f"Environment=PHP_INI_SCAN_DIR={PRZEDSIONEK}/konfiguracja/chmura/php" in wiersze(
            nazwa
        )
        assert not [
            w for w in wiersze(nazwa) if PRODUKCJA in w and not w.startswith("Documentation=")
        ], nazwa


def test_kontrola_cykliczna_i_raport_marzy() -> None:
    """Lekka diagnostyka co 5 minut z kodu wydania, bez zapytań online; raport marży w poniedziałek rano."""
    kontrola = wiersze("danaco-nexus-kontrola.service")
    assert f"ExecStart={PRODUKCJA}/biezaca/deploy/nexus-cli.sh doctor --cykliczny" in kontrola
    assert not [w for w in kontrola if "--online" in w]
    zegar = wiersze("danaco-nexus-kontrola.timer")
    assert "OnUnitActiveSec=5min" in zegar and "WantedBy=timers.target" in zegar
    raport = wiersze("danaco-nexus-raport-marzy.service")
    assert f"ExecStart={PRODUKCJA}/biezaca/deploy/nexus-cli.sh lejek marza --wyslij" in raport
    zegar = wiersze("danaco-nexus-raport-marzy.timer")
    assert (
        "OnCalendar=Mon *-*-* 07:00:00 Europe/Warsaw" in zegar and "WantedBy=timers.target" in zegar
    )


def test_target_uruchamia_kazda_usluge_ktora_sie_do_niego_instaluje() -> None:
    target = jednostki_ns341156()["danaco-nexus.target"]
    chciane = {
        j for w in target.splitlines() if w.startswith("Wants=") for j in w.split("=", 1)[1].split()
    }
    do_targetu = {
        n for n, t in uslugi_ns341156().items() if "WantedBy=danaco-nexus.target" in t.splitlines()
    }
    assert {
        "danaco-nexus-przedsionek.service",
        "danaco-nexus-worker-przedsionek.service",
        "danaco-nexus-chmura-przedsionek.service",
    } <= do_targetu
    assert "danaco-nexus-chmura-cron-przedsionek.timer" in chciane
    assert do_targetu <= chciane
