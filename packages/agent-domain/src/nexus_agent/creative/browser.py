# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/agent-domain/src/nexus_agent/creative/browser.py
# Responsibility:   Implements browser.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl

"""Przeglądarka agenta: jedno okno Chromium na czas zadania, sterowane z Pythona.

Sterownikiem jest ``browser.mjs`` — proces Node z otwartą kartą, który przyjmuje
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

from nexus_agent.db import ADMIN_OWNER
from nexus_agent.programs.paths import program_path
from nexus_agent.sandbox.network_proxy import Join

logger = logging.getLogger(__name__)

DRIVER = Path(__file__).with_name("browser.mjs")
NODE = str(program_path("node", "bin", "node"))
MODULY_NODE = str(program_path("node", "lib", "node_modules"))
BROWSER = str(program_path("playwright"))
# Akcja w przeglądarce (wczytanie strony, kliknięcie z przeładowaniem) potrafi potrwać;
# powyżej tego czasu uznajemy kartę za zawieszoną i zamykamy sterownik.
RESPONSE_LIMIT_S = 90


class BrowserError(Exception):
    """Sterownik nie wystartował albo nie wykonał polecenia."""


#: Najdłuższa ścieżka gniazda uniksowego (``sun_path`` ma 108 bajtów razem z zerem końcowym).
SOCKET_PATH_LIMIT = 107
#: Funkcja zwraca nazwę gniazda konta: 32 znaki szesnastkowe identyfikatora i rozszerzenie.
SOCKET_NAMES_LENGTH = 32 + len(".sock")

_warned_of_tmp = False


def session_directory() -> Path:
    """Funkcja zwraca katalog gniazd sesji przeglądarki, wspólny dla procesu API i serwera MCP
    zadania.

    Oba procesy muszą widzieć ten sam katalog: sterownik zakłada gniazdo w procesie serwera MCP
    (usługa robocza), a podgląd łączy się z nim z procesu API. Usługi mają ``PrivateTmp=true``,
    więc wspólny jest tylko ``TMPDIR`` z konfiguracji (katalog danych), a nie ``/tmp``.
    ``/tmp`` zostaje wyłącznie wtedy, gdy pełna ścieżka gniazda w ``TMPDIR`` przekroczyłaby limit.
    """
    global _warned_of_tmp
    database = Path(tempfile.gettempdir()) / "nexus-przegladarka"
    if len(str(database)) + 1 + SOCKET_NAMES_LENGTH > SOCKET_PATH_LIMIT:
        if not _warned_of_tmp:
            _warned_of_tmp = True
            logger.warning(
                "Katalog tymczasowy %s jest za długi na gniazdo sesji przeglądarki; używam /tmp. "
                "Przy PrivateTmp podgląd na żywo nie zobaczy przeglądarki agenta.",
                tempfile.gettempdir(),
            )
        database = Path("/tmp") / f"nexus-przegladarka-{os.getuid()}"
    database.mkdir(parents=True, exist_ok=True, mode=0o700)
    return database


def account_socket(owner: uuid.UUID) -> Path:
    """Gniazdo sesji przeglądarki konta; istnieje tylko, gdy na koncie działa przeglądarka."""
    return session_directory() / f"{owner.hex}.sock"


def _free_port() -> int:
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return int(sock.getsockname()[1])


#: Zmienne ekranu, których przeglądarka bez okna nie dostaje. Chromium łączy się z podanym
#: ekranem także w trybie bez okna, a przy zawieszonym wspólnym Xvfb przestaje renderować klatki:
#: każde kliknięcie czeka wtedy do limitu czasu.
SCREEN_VARIABLES = frozenset({"DISPLAY", "WAYLAND_DISPLAY", "XAUTHORITY"})


class Browser:
    """Klasa jest uchwytem do procesu sterownika; powstaje jeden na proces serwera MCP (czyli na
    zadanie)."""

    def __init__(self, owner: uuid.UUID | None = None) -> None:
        self._owner = owner
        self._process: subprocess.Popen[str] | None = None
        self._lock = threading.Lock()
        self._network: Join | None = None
        self._relay: subprocess.Popen[bytes] | None = None
        self._proxy_address = ""

    @property
    def owner(self) -> uuid.UUID:
        """Funkcja zwraca konto sesji: jawne albo z ``DANACO_NEXUS_2_OWNER_ID`` serwera MCP
        zadania."""
        if self._owner is not None:
            return self._owner
        text = os.environ.get("DANACO_NEXUS_2_OWNER_ID", "")
        try:
            return uuid.UUID(text) if text else ADMIN_OWNER
        except ValueError:
            return ADMIN_OWNER

    def _environment(self) -> dict[str, str]:
        return {
            **{name: value for name, value in os.environ.items() if name not in SCREEN_VARIABLES},
            "NODE_PATH": MODULY_NODE,
            "DANACO_NEXUS_2_PLAYWRIGHT": f"{MODULY_NODE}/playwright",
            "PLAYWRIGHT_BROWSERS_PATH": BROWSER,
            "DANACO_NEXUS_2_LIVE_SOCKET": str(account_socket(self.owner)),
            "DANACO_NEXUS_2_PROXY_URL": self._proxy_address,
        }

    def _start_proxy(self) -> None:
        """Funkcja uruchamia pośrednik sieci z kontrolą adresu i lokalny przekaźnik TCP dla Chromium
        (bez SOCKS5).

        Pośrednik nasłuchuje na gnieździe uniksowym, a Chromium łączy się przez TCP; most
        (``Lacze.PRZEKAZNIK``) stoi na losowym porcie pętli zwrotnej hosta.
        """
        network = Join()
        try:
            network.open_()
            port = _free_port()
            interpreter = (
                "/usr/bin/python3" if Path("/usr/bin/python3").exists() else sys.executable
            )
            relay = subprocess.Popen(
                [
                    interpreter,
                    "-I",
                    "-S",
                    str(network.directory / "przekaznik.py"),
                    str(network.sock),
                    str(port),
                ],
                stdin=subprocess.DEVNULL,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
        except BaseException:
            network.close()
            raise
        self._network, self._relay = network, relay
        end = time.monotonic() + 5
        while time.monotonic() < end:
            try:
                with socket.create_connection(("127.0.0.1", port), timeout=0.2):
                    break
            except OSError:
                time.sleep(0.05)
        else:
            self._release_proxy()
            raise BrowserError("Nie udało się uruchomić pośrednika sieci przeglądarki.")
        self._proxy_address = f"http://127.0.0.1:{port}"

    def _release_proxy(self) -> None:
        relay, self._relay = self._relay, None
        network, self._network = self._network, None
        self._proxy_address = ""
        if relay is not None:
            relay.kill()
            relay.wait(timeout=5)
        if network is not None:
            network.close()

    def _start(self) -> subprocess.Popen[str]:
        if not DRIVER.is_file():
            raise BrowserError("Brak sterownika przeglądarki na serwerze.")
        if not Path(NODE).exists():
            raise BrowserError("Brak środowiska Node do uruchomienia przeglądarki.")
        self._release_proxy()  # Po padzie poprzedniego sterownika stary pośrednik nie może zostać.
        self._start_proxy()
        try:
            return subprocess.Popen(
                [NODE, str(DRIVER)],
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                # Strumień błędów nie jest czytany, więc rura by się zapełniła i zawiesiła
                # sterownik.
                stderr=subprocess.DEVNULL,
                text=True,
                encoding="utf-8",
                errors="replace",
                env=self._environment(),
                cwd=MODULY_NODE,
            )
        except BaseException:
            self._release_proxy()
            raise

    def command(self, data: dict[str, Any]) -> dict[str, Any]:
        """Wysyła polecenie do sterownika i zwraca odpowiedź (stan karty albo błąd)."""
        with self._lock:
            if self._process is None or self._process.poll() is not None:
                self._process = self._start()
            process = self._process
            assert process.stdin is not None and process.stdout is not None
            try:
                process.stdin.write(json.dumps(data, ensure_ascii=False) + "\n")
                process.stdin.flush()
            except (BrokenPipeError, ValueError) as error:
                self._finish()
                raise BrowserError("Przeglądarka przestała odpowiadać.") from error

            row = self._read(process)
            try:
                response = json.loads(row)
            except ValueError as error:
                self._finish()
                raise BrowserError("Przeglądarka zwróciła nieczytelną odpowiedź.") from error
            if not response.get("ok"):
                raise BrowserError(str(response.get("error") or "Nie udało się wykonać działania."))
            return response

    def _read(self, process: subprocess.Popen[str]) -> str:
        """Jeden wiersz odpowiedzi z limitem czasu (wątek, bo strumień nie ma timeoutu)."""
        result: list[str] = []

        def fetch() -> None:
            assert process.stdout is not None
            result.append(process.stdout.readline())

        watek = threading.Thread(target=fetch, daemon=True)
        watek.start()
        watek.join(RESPONSE_LIMIT_S)
        if watek.is_alive() or not result or not result[0]:
            self._finish()
            raise BrowserError("Strona nie odpowiedziała w wyznaczonym czasie.")
        return result[0]

    def _finish(self, gracefully: bool = False) -> None:
        process, self._process = self._process, None
        if process is None:
            self._release_proxy()
            return
        if gracefully and process.stdin is not None:
            # Koniec wejścia: sterownik sam zamyka Chromium, gniazdo sesji i kończy pracę.
            try:
                process.stdin.close()
                process.wait(timeout=5)
            except (subprocess.TimeoutExpired, OSError, ValueError):
                pass
        if process.poll() is None:
            process.kill()
        try:
            process.communicate(timeout=5)
        except (
            subprocess.TimeoutExpired,
            ValueError,
            OSError,
        ):  # pragma: no cover - proces już nie żyje
            pass
        self._release_proxy()
        self._delete_dead_socket()

    def _delete_dead_socket(self) -> None:
        """Gniazdo po zabitym sterowniku zostaje w katalogu; żywego (innej sesji konta)
        nie ruszamy."""
        sock = account_socket(self.owner)
        if not sock.exists():
            return
        with socket.socket(socket.AF_UNIX) as trial:
            trial.settimeout(0.5)
            try:
                trial.connect(str(sock))
            except OSError:
                sock.unlink(missing_ok=True)

    def close(self) -> None:
        """Zamyka okno i kończy sterownik (wywoływane przy sprzątaniu po zadaniu)."""
        with self._lock:
            self._finish(gracefully=True)


_browser = Browser()


def browser() -> Browser:
    """Przeglądarka tego procesu (jedna na zadanie)."""
    return _browser

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
