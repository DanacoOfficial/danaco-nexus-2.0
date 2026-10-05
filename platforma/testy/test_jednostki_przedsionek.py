"""Przedsionek oddzielony od produkcji: konto, gniazda przez katalog wspólny i własny Valkey."""

from __future__ import annotations

from sciezki import SZABLONY, wartosci_ns341156, zaleznosci, zapis
from uslugi.jednostki import renderuj, renderuj_katalog

PRODUKCJA = "/danaco/nexus/aplikacja/produkcja"
PRZEDSIONEK = "/danaco/nexus/aplikacja/przedsionek"
ODDZIELONE = {
    "PRZEDSIONEK_UZYTKOWNIK": "danaco-nexus-test",
    "PRZEDSIONEK_GRUPA": "danaco-nexus-test",
    "PRZEDSIONEK_GNIAZDA": "/run/danaco-nexus-gniazda",
    "GNIAZDA_WSPOLNE": "/run/danaco-nexus-gniazda",
    "PRZEDSIONEK_VALKEY": "danaco-nexus-valkey-przedsionek.service",
}


def _jednostki_oddzielone() -> dict[str, str]:
    return renderuj_katalog(SZABLONY, {**wartosci_ns341156(), **ODDZIELONE}, None)


def test_oddzielony_przedsionek_nie_siega_katalogow_produkcji() -> None:
    jednostki = _jednostki_oddzielone()
    for nazwa in (
        "danaco-nexus-przedsionek.service",
        "danaco-nexus-worker-przedsionek.service",
        "danaco-nexus-valkey-przedsionek.service",
    ):
        w = jednostki[nazwa].splitlines()
        assert "User=danaco-nexus-test" in w and "Group=danaco-nexus-test" in w, nazwa
        # Poza wpisem dokumentacji żaden wiersz nie wskazuje katalogów produkcji.
        assert not [x for x in w if PRODUKCJA in x and not x.startswith("Documentation=")], nazwa
    assert zapis(jednostki["danaco-nexus-przedsionek.service"]) == {
        f"{PRZEDSIONEK}/dane",
        f"{PRZEDSIONEK}/logi",
        "/run/danaco-nexus-gniazda",
    }


def test_oddzielony_przedsionek_ma_wlasny_valkey() -> None:
    jednostki = _jednostki_oddzielone()
    for nazwa in ("danaco-nexus-przedsionek.service", "danaco-nexus-worker-przedsionek.service"):
        zal = zaleznosci(jednostki[nazwa])
        assert "danaco-nexus-valkey-przedsionek.service" in zal["Wants"] & zal["After"], nazwa
        assert "danaco-nexus-valkey.service" not in zal["Wants"] | zal["After"], nazwa
    valkey = jednostki["danaco-nexus-valkey-przedsionek.service"]
    assert f"--unixsocket {PRZEDSIONEK}/dane/run/valkey.sock" in valkey
    assert "WantedBy=danaco-nexus-przedsionek.service" in valkey.splitlines()


def test_postgres_dostaje_katalog_gniazd_przedsionka_bez_ryzyka_dla_produkcji() -> None:
    postgres = _jednostki_oddzielone()["danaco-nexus-postgres.service"]
    assert f"unix_socket_directories={PRODUKCJA}/dane/run,/run/danaco-nexus-gniazda" in postgres
    # Z „-”: brak katalogu gniazd przedsionka nie może zatrzymać bazy produkcji.
    assert "-/run/danaco-nexus-gniazda" in zapis(postgres)


def test_przed_oddzieleniem_postgres_ma_jeden_katalog_gniazd() -> None:
    wartosci = wartosci_ns341156()
    assert wartosci["GNIAZDA_WSPOLNE"] == ""
    szablon = (SZABLONY / "danaco-nexus-postgres.service.szablon").read_text(encoding="utf-8")
    jednostka = renderuj(szablon, wartosci)
    assert (
        "danaco-nexus-gniazda" not in jednostka and jednostka.count("unix_socket_directories=") == 1
    )
