"""Przeglądarka agenta: jedno okno Chromium na czas zadania, sterowane z Pythona.

Sterownikiem jest ``przegladarka.mjs`` — proces Node z otwartą kartą, który przyjmuje
polecenia wierszami JSON. Trzymamy go po stronie serwera MCP (jeden proces na zadanie),
więc kolejne wywołania narzędzi trafiają na tę samą kartę: agent może otworzyć stronę,
kliknąć, wypełnić formularz i przejść dalej, zamiast za każdym razem zaczynać od adresu.

Adresy przechodzą przez ``research.web.check_url`` — tę samą ochronę przed SSRF, co odczyt
strony po HTTP. Cały ruch Chromium (także przekierowania i zasoby strony) idzie przez pośrednika
sieci (``agent.posrednik_sieci``), który łączy się wyłącznie z adresami publicznymi, więc sieć
wewnętrzna serwera nie jest dla przeglądarki dostępna ani tą drogą.

Ta sama karta jest widoczna dla użytkownika (``api.modules.przegladarka_na_zywo``): sterownik
nasłuchuje na gnieździe uniksowym konta i udostępnia sesję CDP. Gniazdo jest też rejestrem
sesji — jedna przeglądarka na konto.
"""

from __future__ import annotations

import json
import logging
import os
import socket
import subprocess
import sys
import tempfile
import threading
import time
import uuid
from pathlib import Path
from typing import Any

from nexus_agent.sandbox.network_proxy import Lacze
from nexus_agent.db import ADMIN_OWNER
from nexus_agent.programs.paths import sciezka_programu

logger = logging.getLogger(__name__)

STEROWNIK = Path(__file__).with_name("przegladarka.mjs")
NODE = str(sciezka_programu("node", "bin", "node"))
MODULY_NODE = str(sciezka_programu("node", "lib", "node_modules"))
PRZEGLADARKI = str(sciezka_programu("playwright"))
# Akcja w przeglądarce (wczytanie strony, kliknięcie z przeładowaniem) potrafi potrwać;
# powyżej tego czasu uznajemy kartę za zawieszoną i zamykamy sterownik.
LIMIT_ODPOWIEDZI_S = 90


class BladPrzegladarki(Exception):
    """Sterownik nie wystartował albo nie wykonał polecenia."""


#: Najdłuższa ścieżka gniazda uniksowego (``sun_path`` ma 108 bajtów razem z zerem końcowym).
LIMIT_SCIEZKI_GNIAZDA = 107
#: Nazwa gniazda konta: 32 znaki szesnastkowe identyfikatora i rozszerzenie.
DLUGOSC_NAZWY_GNIAZDA = 32 + len(".sock")

_ostrzezono_o_tmp = False


def katalog_sesji() -> Path:
    """Katalog gniazd sesji przeglądarki, wspólny dla procesu API i serwera MCP zadania.

    Oba procesy muszą widzieć ten sam katalog: sterownik zakłada gniazdo w procesie serwera MCP
    (usługa robocza), a podgląd łączy się z nim z procesu API. Usługi mają ``PrivateTmp=true``,
    więc wspólny jest tylko ``TMPDIR`` z konfiguracji (katalog danych), a nie ``/tmp``.
    ``/tmp`` zostaje wyłącznie wtedy, gdy pełna ścieżka gniazda w ``TMPDIR`` przekroczyłaby limit.
    """
    global _ostrzezono_o_tmp
    baza = Path(tempfile.gettempdir()) / "nexus-przegladarka"
    if len(str(baza)) + 1 + DLUGOSC_NAZWY_GNIAZDA > LIMIT_SCIEZKI_GNIAZDA:
        if not _ostrzezono_o_tmp:
            _ostrzezono_o_tmp = True
            logger.warning(
                "Katalog tymczasowy %s jest za długi na gniazdo sesji przeglądarki; używam /tmp. "
                "Przy PrivateTmp podgląd na żywo nie zobaczy przeglądarki agenta.",
                tempfile.gettempdir(),
            )
        baza = Path("/tmp") / f"nexus-przegladarka-{os.getuid()}"
    baza.mkdir(parents=True, exist_ok=True, mode=0o700)
    return baza


def gniazdo_konta(wlasciciel: uuid.UUID) -> Path:
    """Gniazdo sesji przeglądarki konta; istnieje tylko, gdy na koncie działa przeglądarka."""
    return katalog_sesji() / f"{wlasciciel.hex}.sock"


def _wolny_port() -> int:
    with socket.socket() as gniazdo:
        gniazdo.bind(("127.0.0.1", 0))
        return int(gniazdo.getsockname()[1])


#: Zmienne ekranu, których przeglądarka bez okna nie dostaje. Chromium łączy się z podanym
#: ekranem także w trybie bez okna, a przy zawieszonym wspólnym Xvfb przestaje renderować klatki:
#: każde kliknięcie czeka wtedy do limitu czasu.
ZMIENNE_EKRANU = frozenset({"DISPLAY", "WAYLAND_DISPLAY", "XAUTHORITY"})


class Przegladarka:
    """Uchwyt do procesu sterownika; jeden na proces serwera MCP (czyli na zadanie)."""

    def __init__(self, wlasciciel: uuid.UUID | None = None) -> None:
        self._wlasciciel = wlasciciel
        self._proces: subprocess.Popen[str] | None = None
        self._zamek = threading.Lock()
        self._siec: Lacze | None = None
        self._przekaznik: subprocess.Popen[bytes] | None = None
        self._adres_posrednika = ""

    @property
    def wlasciciel(self) -> uuid.UUID:
        """Konto sesji: jawne albo z ``NEXUS_OWNER_ID`` serwera MCP zadania."""
        if self._wlasciciel is not None:
            return self._wlasciciel
        tekst = os.environ.get("NEXUS_OWNER_ID", "")
        try:
            return uuid.UUID(tekst) if tekst else ADMIN_OWNER
        except ValueError:
            return ADMIN_OWNER

    def _srodowisko(self) -> dict[str, str]:
        return {
            **{nazwa: wartosc for nazwa, wartosc in os.environ.items() if nazwa not in ZMIENNE_EKRANU},
            "NODE_PATH": MODULY_NODE,
            "NEXUS_PLAYWRIGHT": f"{MODULY_NODE}/playwright",
            "PLAYWRIGHT_BROWSERS_PATH": PRZEGLADARKI,
            "NEXUS_GNIAZDO_NA_ZYWO": str(gniazdo_konta(self.wlasciciel)),
            "NEXUS_PROXY_URL": self._adres_posrednika,
        }

    def _uruchom_posrednika(self) -> None:
        """Pośrednik sieci z kontrolą adresu i lokalny przekaźnik TCP dla Chromium (bez SOCKS5).

        Pośrednik nasłuchuje na gnieździe uniksowym, a Chromium łączy się przez TCP; most
        (``Lacze.PRZEKAZNIK``) stoi na losowym porcie pętli zwrotnej hosta.
        """
        siec = Lacze()
        try:
            siec.otworz()
            port = _wolny_port()
            interpreter = "/usr/bin/python3" if Path("/usr/bin/python3").exists() else sys.executable
            przekaznik = subprocess.Popen(  # noqa: S603 - stałe argumenty, bez powłoki
                [interpreter, "-I", "-S", str(siec.katalog / "przekaznik.py"), str(siec.gniazdo), str(port)],
                stdin=subprocess.DEVNULL,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
        except BaseException:
            siec.zamknij()
            raise
        self._siec, self._przekaznik = siec, przekaznik
        koniec = time.monotonic() + 5
        while time.monotonic() < koniec:
            try:
                with socket.create_connection(("127.0.0.1", port), timeout=0.2):
                    break
            except OSError:
                time.sleep(0.05)
        else:
            self._zwolnij_posrednika()
            raise BladPrzegladarki("Nie udało się uruchomić pośrednika sieci przeglądarki.")
        self._adres_posrednika = f"http://127.0.0.1:{port}"

    def _zwolnij_posrednika(self) -> None:
        przekaznik, self._przekaznik = self._przekaznik, None
        siec, self._siec = self._siec, None
        self._adres_posrednika = ""
        if przekaznik is not None:
            przekaznik.kill()
            przekaznik.wait(timeout=5)
        if siec is not None:
            siec.zamknij()

    def _uruchom(self) -> subprocess.Popen[str]:
        if not STEROWNIK.is_file():
            raise BladPrzegladarki("Brak sterownika przeglądarki na serwerze.")
        if not Path(NODE).exists():
            raise BladPrzegladarki("Brak środowiska Node do uruchomienia przeglądarki.")
        self._zwolnij_posrednika()  # po padzie poprzedniego sterownika stary pośrednik nie może zostać
        self._uruchom_posrednika()
        try:
            return subprocess.Popen(  # noqa: S603 - stała ścieżka, bez powłoki
                [NODE, str(STEROWNIK)],
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                # Strumień błędów nie jest czytany, więc rura by się zapełniła i zawiesiła sterownik.
                stderr=subprocess.DEVNULL,
                text=True,
                encoding="utf-8",
                errors="replace",
                env=self._srodowisko(),
                cwd=MODULY_NODE,
            )
        except BaseException:
            self._zwolnij_posrednika()
            raise

    def polecenie(self, dane: dict[str, Any]) -> dict[str, Any]:
        """Wysyła polecenie do sterownika i zwraca odpowiedź (stan karty albo błąd)."""
        with self._zamek:
            if self._proces is None or self._proces.poll() is not None:
                self._proces = self._uruchom()
            proces = self._proces
            assert proces.stdin is not None and proces.stdout is not None
            try:
                proces.stdin.write(json.dumps(dane, ensure_ascii=False) + "\n")
                proces.stdin.flush()
            except (BrokenPipeError, ValueError) as blad:
                self._zakoncz()
                raise BladPrzegladarki("Przeglądarka przestała odpowiadać.") from blad

            wiersz = self._czytaj(proces)
            try:
                odpowiedz = json.loads(wiersz)
            except ValueError as blad:
                self._zakoncz()
                raise BladPrzegladarki("Przeglądarka zwróciła nieczytelną odpowiedź.") from blad
            if not odpowiedz.get("ok"):
                raise BladPrzegladarki(str(odpowiedz.get("blad") or "Nie udało się wykonać działania."))
            return odpowiedz

    def _czytaj(self, proces: subprocess.Popen[str]) -> str:
        """Jeden wiersz odpowiedzi z limitem czasu (wątek, bo strumień nie ma timeoutu)."""
        wynik: list[str] = []

        def pobierz() -> None:
            assert proces.stdout is not None
            wynik.append(proces.stdout.readline())

        watek = threading.Thread(target=pobierz, daemon=True)
        watek.start()
        watek.join(LIMIT_ODPOWIEDZI_S)
        if watek.is_alive() or not wynik or not wynik[0]:
            self._zakoncz()
            raise BladPrzegladarki("Strona nie odpowiedziała w wyznaczonym czasie.")
        return wynik[0]

    def _zakoncz(self, lagodnie: bool = False) -> None:
        proces, self._proces = self._proces, None
        if proces is None:
            self._zwolnij_posrednika()
            return
        if lagodnie and proces.stdin is not None:
            # Koniec wejścia: sterownik sam zamyka Chromium, gniazdo sesji i kończy pracę.
            try:
                proces.stdin.close()
                proces.wait(timeout=5)
            except (subprocess.TimeoutExpired, OSError, ValueError):
                pass
        if proces.poll() is None:
            proces.kill()
        try:
            proces.communicate(timeout=5)
        except (subprocess.TimeoutExpired, ValueError, OSError):  # pragma: no cover - proces już nie żyje
            pass
        self._zwolnij_posrednika()
        self._usun_martwe_gniazdo()

    def _usun_martwe_gniazdo(self) -> None:
        """Gniazdo po zabitym sterowniku zostaje w katalogu; żywego (innej sesji konta) nie ruszamy."""
        gniazdo = gniazdo_konta(self.wlasciciel)
        if not gniazdo.exists():
            return
        with socket.socket(socket.AF_UNIX) as proba:
            proba.settimeout(0.5)
            try:
                proba.connect(str(gniazdo))
            except OSError:
                gniazdo.unlink(missing_ok=True)

    def zamknij(self) -> None:
        """Zamyka okno i kończy sterownik (wywoływane przy sprzątaniu po zadaniu)."""
        with self._zamek:
            self._zakoncz(lagodnie=True)


_przegladarka = Przegladarka()


def przegladarka() -> Przegladarka:
    """Przeglądarka tego procesu (jedna na zadanie)."""
    return _przegladarka
