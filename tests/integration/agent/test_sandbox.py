"""Piaskownica agenta: co proces CLI widzi, a czego nie.

Instrukcja trybu Kod mówiła agentowi „nie wychodź poza katalog projektu”, ale ani Read, ani
Bash tego nie egzekwowały — wystarczyła ścieżka bezwzględna, żeby przeczytać kod Nexusa albo
cudzy projekt na serwerze. Te testy sprawdzają, że ograniczenie robi teraz jądro: w przestrzeni
montowań procesu CLI tamtych katalogów po prostu nie ma.

Bez działającego ``bwrap`` testy są pomijane — poza serwerem to normalne. Na serwerze
koordynator ustawia ``NEXUS_WYMAGAJ_PIASKOWNICY=1``: wtedy brak piaskownicy jest błędem
każdego testu, bo pominięcie przeszłoby po cichu tam, gdzie agent kont klientów odmawia pracy.
"""

from __future__ import annotations

import contextlib
import os
import socket
import subprocess
from collections.abc import Iterator
from pathlib import Path

import pytest

from nexus.agent import piaskownica
from nexus.agent.runner import piaskownica_wlaczona
from nexus.config import Settings

WYMAGANA = os.environ.get("NEXUS_WYMAGAJ_PIASKOWNICY", "") == "1"

pytestmark = pytest.mark.skipif(not WYMAGANA and not piaskownica.dostepna(), reason="bwrap niedostępny")


@pytest.fixture(autouse=True)
def _piaskownica_wymagana() -> None:
    """Z ``NEXUS_WYMAGAJ_PIASKOWNICY=1`` niedziałający ``bwrap`` to błąd, nie pominięcie.

    Błąd w przygotowaniu testu, a nie przy imporcie modułu: błąd zbierania testów przerwałby
    cały przebieg pytest i ukrył wyniki pozostałych plików.
    """
    if WYMAGANA and not piaskownica.dostepna():
        pytest.fail(
            "NEXUS_WYMAGAJ_PIASKOWNICY=1, a bwrap nie działa na tym serwerze — agent kont klientów "
            "odmawia pracy. Sprawdź pakiet bubblewrap i sysctl "
            "kernel.apparmor_restrict_unprivileged_userns (ma być 0).",
            pytrace=False,
        )


KOD_NEXUSA = Path(__file__).resolve().parents[1] / "nexus" / "agent" / "runner.py"


def w_piaskownicy(polecenie: str, projekt: Path) -> str:
    """Uruchamia polecenie powłoki w piaskownicy z jednym katalogiem do zapisu."""
    args = piaskownica.polecenie(
        piaskownica.znajdz_bwrap(),
        ["/usr/bin/sh", "-c", polecenie],
        cwd=projekt,
        zapis=(projekt,),
    )
    wynik = subprocess.run(args, capture_output=True, text=True, timeout=60, check=False)
    return wynik.stdout + wynik.stderr


def test_projekt_uzytkownika_jest_widoczny(tmp_path: Path) -> None:
    (tmp_path / "notatka.txt").write_text("treść użytkownika\n", encoding="utf-8")
    assert "treść użytkownika" in w_piaskownicy("cat notatka.txt", tmp_path)


def test_kod_nexusa_jest_niewidoczny(tmp_path: Path) -> None:
    assert KOD_NEXUSA.is_file(), "test nie ma sensu bez pliku odniesienia"
    wyjscie = w_piaskownicy(f"cat {KOD_NEXUSA} 2>&1", tmp_path)
    assert "No such file" in wyjscie or "Nie ma" in wyjscie
    assert "Przebieg agenta" not in wyjscie


def test_pozostale_projekty_serwera_sa_niewidoczne(tmp_path: Path) -> None:
    """Na dysku stoją inne projekty, kod Nexusa i dane kont; agent jednego konta nie ma wstępu do żadnego.

    Korzeń drzewa serwera wyznacza konfiguracja piaskownicy (katalog nad ``TOOLCHAIN``), a nie
    ścieżka zapisana w teście: układ katalogów różni się między serwerami, a test ma sprawdzać
    na każdym, zamiast pomijać się po cichu. Z korzenia widać wyłącznie łańcuch narzędzi i drogę
    do katalogu roboczego. Sama droga musi istnieć, więc jej kolejne człony są w piaskownicy
    widoczne jako puste katalogi. Liczy się to, że nic poza wskazanym katalogiem nie ma
    zawartości — i to sprawdza ten test.
    """
    if not piaskownica.TOOLCHAIN.is_dir():
        pytest.skip("brak łańcucha narzędzi serwera")
    korzen = piaskownica.TOOLCHAIN.parent
    widoczne = set(w_piaskownicy(f"ls -A {korzen} 2>&1", tmp_path).split())
    na_dysku = {p.name for p in korzen.iterdir()} - {piaskownica.TOOLCHAIN.name}
    assert piaskownica.TOOLCHAIN.name in widoczne, f"piaskownica nie pokazała korzenia: {widoczne}"
    assert na_dysku, "test nie ma sensu, gdy obok łańcucha narzędzi nic nie leży"
    # Katalog roboczy leży czasem pod korzeniem (bramka z sesji agenta ustawia TMPDIR w .tmp
    # projektu): wtedy jego człony są widoczne, ale tylko jako droga — bez zawartości.
    roboczy = tmp_path.resolve()
    droga = roboczy.relative_to(korzen).parts if roboczy.is_relative_to(korzen) else ()
    obce = (widoczne & na_dysku) - set(droga[:1])
    assert not obce, f"agent widzi cudze katalogi serwera: {obce}"
    for glebokosc in range(1, len(droga)):
        poziom = korzen.joinpath(*droga[:glebokosc])
        wnetrze = w_piaskownicy(f"ls -A {poziom} 2>&1", tmp_path).split()
        assert wnetrze == [droga[glebokosc]], f"w {poziom} widać więcej niż drogę: {wnetrze}"


def test_lancuch_narzedzi_zostaje_dostepny(tmp_path: Path) -> None:
    """Bez programów serwera moduł Kod nie miałby czym budować ani testować."""
    assert "bin" in w_piaskownicy("ls /danaco/programy", tmp_path)


def test_zapis_poza_wskazanym_katalogiem_jest_niemozliwy(tmp_path: Path) -> None:
    wyjscie = w_piaskownicy("touch /usr/proba 2>&1; echo koniec", tmp_path)
    assert "koniec" in wyjscie
    assert not Path("/usr/proba").exists()


# --- sieć (KR-2) -------------------------------------------------------------------------


#: Usługi serwera na pętli zwrotnej: API Nexusa, Qdrant, serwer chmury.
USLUGI_SERWERA = (8930, 6335, 8940)


def _proba(port: int) -> str:
    return f"(exec 3<>/dev/tcp/127.0.0.1/{port}) 2>/dev/null && echo {port}:polaczenie || echo {port}:brak"


@contextlib.contextmanager
def _nasluch() -> Iterator[int]:
    """Własny serwer na pętli zwrotnej hosta — usługi serwera nie muszą akurat działać."""
    with socket.create_server(("127.0.0.1", 0)) as serwer:
        yield serwer.getsockname()[1]


def test_petla_zwrotna_serwera_jest_poza_zasiegiem(tmp_path: Path) -> None:
    """Domyślna piaskownica nie ma sieci hosta: API, Qdrant i chmura są nieosiągalne."""
    with _nasluch() as port:
        with socket.create_connection(("127.0.0.1", port), timeout=5):
            pass  # z hosta port jest osiągalny — inaczej test niczego by nie dowodził
        porty = (port, *USLUGI_SERWERA)
        wyjscie = w_piaskownicy("; ".join(_proba(p) for p in porty), tmp_path)
    assert wyjscie.split() == [f"{p}:brak" for p in porty]


def test_przez_posrednika_tez_nie_ma_drogi_do_uslug_serwera(tmp_path: Path, monkeypatch) -> None:
    """Łącze pośrednika daje internet, ale pętli zwrotnej serwera nie — nawet na dozwolonym porcie."""
    from nexus.agent import posrednik_sieci

    with _nasluch() as port:
        monkeypatch.setattr(posrednik_sieci, "porty_dozwolone", lambda: frozenset({80, 443, port}))
        skrypt = (
            f"{_proba(port)}; echo $HTTPS_PROXY; "
            "exec 3<>/dev/tcp/127.0.0.1/3128; "
            f"printf 'CONNECT 127.0.0.1:{port} HTTP/1.1\\r\\n\\r\\n' >&3; head -c 12 <&3; echo"
        )
        with posrednik_sieci.Lacze() as lacze:
            args = piaskownica.polecenie(
                piaskownica.znajdz_bwrap(),
                ["/usr/bin/bash", "-c", skrypt],
                cwd=tmp_path,
                zapis=(tmp_path,),
                posrednik=lacze,
            )
            wynik = subprocess.run(args, capture_output=True, text=True, timeout=60, check=False)
    oczekiwane = [f"{port}:brak", "http://127.0.0.1:3128", "HTTP/1.1 403"]
    assert wynik.stdout.splitlines() == oczekiwane, wynik.stderr


def test_ustawienie_wylacza_piaskownice() -> None:
    assert piaskownica_wlaczona(Settings(agent_piaskownica=False)) is False


# --- środowisko procesu ------------------------------------------------------------------


def test_srodowisko_serwera_nie_wchodzi_do_piaskownicy(tmp_path: Path, monkeypatch) -> None:
    """W środowisku procesu roboczego stoi adres bazy i ścieżki do plików z kluczami.

    `bwrap` bez `--clearenv` dziedziczy je w całości, a program uruchomiony w piaskownicy
    (`node -p process.env`, `python -c "import os;print(os.environ)"`) wypisuje je jednym
    poleceniem. Sekretów i tak nie widać — ale adresy, ścieżki i nazwy usług wewnętrznych
    to wyciek, którego nie musi być.
    """
    monkeypatch.setenv("NEXUS_TAJNE", "sekret-do-wykrycia")
    monkeypatch.setenv("NEXUS_DATABASE_URL", "postgresql://ktos:haslo@host/baza")
    wyjscie = w_piaskownicy("env", tmp_path)
    assert "sekret-do-wykrycia" not in wyjscie
    assert "postgresql://" not in wyjscie
    widoczne = {wiersz.split("=", 1)[0] for wiersz in wyjscie.splitlines() if "=" in wiersz}
    assert not {nazwa for nazwa in widoczne if nazwa.startswith("NEXUS_")}
    # To, bez czego programy nie ruszą, zostaje.
    assert {"PATH", "HOME"} <= widoczne


def test_wykaz_zmiennych_buduje_srodowisko_od_zera(monkeypatch) -> None:
    """Wykaz jest dodający, nie odejmujący — nowa zmienna nie przecieka sama z siebie."""
    monkeypatch.setenv("NEXUS_NOWA_ZMIENNA", "cokolwiek")
    czyste = piaskownica.srodowisko(dom="/tmp/dom")
    assert "NEXUS_NOWA_ZMIENNA" not in czyste
    assert czyste["HOME"] == "/tmp/dom" and czyste["TMPDIR"] == "/tmp/dom"
    assert czyste["PATH"]


def test_srodowisko_cli_przepuszcza_tylko_ustawienia_cli() -> None:
    """Proces CLI dostaje swoje zmienne; konfiguracja Nexusa zostaje po stronie serwera."""
    from nexus.agent.runner import srodowisko_cli

    czyste = srodowisko_cli(
        {
            "CLAUDE_CONFIG_DIR": "/profil",
            "CLAUDE_CODE_OAUTH_TOKEN": "token",
            "MCP_TIMEOUT": "1000",
            "NEXUS_DATABASE_URL": "postgresql://ktos:haslo@host/baza",
            "NEXUS_PLATNOSCI_STRIPE_KLUCZ_PLIK": "/dane/stripe",
            "HOME": "/dom",
        }
    )
    assert czyste["CLAUDE_CONFIG_DIR"] == "/profil"
    assert czyste["CLAUDE_CODE_OAUTH_TOKEN"] == "token"
    assert czyste["MCP_TIMEOUT"] == "1000"
    assert czyste["HOME"] == "/dom"
    assert not [nazwa for nazwa in czyste if nazwa.startswith("NEXUS_")]
