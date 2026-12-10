# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/agent-domain/src/nexus_agent/sandbox/network_proxy.py
# Responsibility:   Implements network_proxy.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl

"""Pośrednik HTTP(S) dla programów w piaskownicy: internet tak, usługi serwera nie.

Programy uruchamiane przez ``run_program`` mają wyjście do sieci. Samo ``--share-net`` wpuściłoby
je jednak do przestrzeni sieciowej serwera, a tam na pętli zwrotnej słuchają usługi bez
uwierzytelnienia: baza, Qdrant, Valkey, API Nexusa i sąsiednich projektów. Program jednego
klienta dostałby drogę do danych wszystkich.

Dlatego piaskownica zostaje bez sieci, a ruch idzie przez ten pośrednik — tą samą drogą
(``Lacze``) także proces CLI agenta i terminal modułu Kod. Pośrednik działa poza piaskownicą na
gnieździe uniksowym, przyjmuje ``CONNECT`` (HTTPS) i zwykłe żądania HTTP, sam rozwiązuje nazwę
i łączy się wyłącznie z adresem publicznym (``is_global``) na porcie z listy
(``DANACO_NEXUS_2_PROXY_PORTS``, domyślnie 80 i 443). Pętla, sieci prywatne, adresy lokalne łącza
(w tym metadane chmury), CGNAT i adresy zarezerwowane dostają odmowę, a tak samo adresy samego
serwera (``DANACO_NEXUS_2_PROXY_OWN_ADDRESSES`` i adresy interfejsów): są publiczne, a słuchają na
nich usługi otwarte na wszystkich adresach, między innymi poczta na 25, 465, 587 i 993. Adres
sprawdzany
jest po rozwiązaniu nazwy, a połączenie idzie do sprawdzonego adresu, więc podmiana DNS między
sprawdzeniem a połączeniem niczego nie daje.

W piaskownicy gniazdo wystawia ``PRZEKAZNIK`` pod ``127.0.0.1:3128``; programy biorą je ze
zmiennych ``HTTP_PROXY`` i ``HTTPS_PROXY``.
"""

from __future__ import annotations

import asyncio
import logging
import shlex
import shutil
import socket
import tempfile
from pathlib import Path
from typing import Self

from nexus_agent.sandbox import network_policy
from nexus_agent.sandbox.model_gateway import GATEWAY_PORT, GatewayConfig, ModelGateway
from nexus_agent.sandbox.network_policy import (
    ADDRESS,
    PORT,
    Denial,
)
from nexus_agent.sandbox.socket_server import (
    MAX_HEADERS,
    ThreadedServer,
    pump,
    read_headers,
    respond,
)

logger = logging.getLogger(__name__)


CONNECTION_TIME_S = 20


#: Java zmiennych ``*_PROXY`` nie czyta: przekaźnik dostaje z właściwości systemowych. Maven — z
#: tych
#: właściwości w ``MAVEN_OPTS`` i w transporcie ``wagon`` (domyślny transport Mavena 3.9 ich nie
#: czyta),
#: Gradle — z ``systemProp.*`` w ``gradle.properties`` katalogu ``GRADLE_USER_HOME`` (wrapper i
#: demon;
#: ``piaskownica.ustawienia_gradle``). Bez tego ``flutter build appbundle`` kończył się
#: ``UnknownHostException: services.gradle.org``. Nie przez ``JDK_JAVA_OPTIONS``: launcher wypisuje
#: wtedy przy każdym uruchomieniu uwagę na standardowe wyjście błędów (``java -version``).
JAVA_PROPERTIES = {
    "http.proxyHost": "127.0.0.1",
    "http.proxyPort": str(PORT),
    "https.proxyHost": "127.0.0.1",
    "https.proxyPort": str(PORT),
    "http.nonProxyHosts": "localhost|127.0.0.1",
}


MAVEN_VIA_PROXY = " ".join(
    [
        *(f"-D{name}={value}" for name, value in JAVA_PROPERTIES.items()),
        "-Dmaven.resolver.transport=wagon",
    ]
)


#: Zmienne, z których programy w piaskownicy biorą przekaźnik: Claude Code, curl, git, pip, npm
#: i Node od wersji 24 (``NODE_USE_ENV_PROXY``). Pętla zwrotna piaskownicy jest osiągana wprost.
VARIABLES = {
    **dict.fromkeys(("HTTP_PROXY", "HTTPS_PROXY", "http_proxy", "https_proxy"), ADDRESS),
    **dict.fromkeys(("NO_PROXY", "no_proxy"), "localhost,127.0.0.1,::1"),
    "NODE_USE_ENV_PROXY": "1",
}


#: Gniazda pośrednika w krótkim katalogu: ścieżka gniazda uniksowego ma limit 108 bajtów,
#: a katalog zadania leży głęboko.
SOCKETS_DIRECTORY = Path(tempfile.gettempdir()) / "nexus-siec"


SHELL = "/usr/bin/bash"


#: Przekaźnik uruchamiany w piaskownicy systemowym ``python3``: łączy ``127.0.0.1:PORT``
#: z gniazdem pośrednika. Bez własnej logiki — decyzje zapadają poza piaskownicą.
RELAY = """\
import socket, sys, threading

gniazdo, port = sys.argv[1], int(sys.argv[2])
serwer = socket.socket()
serwer.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
serwer.bind(("127.0.0.1", port))
serwer.listen(64)


def pompa(zrodlo, cel):
    try:
        while True:
            dane = zrodlo.recv(65536)
            if not dane:
                break
            cel.sendall(dane)
    except OSError:
        pass
    finally:
        for strona in (zrodlo, cel):
            try:
                strona.shutdown(socket.SHUT_RDWR)
            except OSError:
                pass


def obsluz(klient):
    try:
        wyjscie = socket.socket(socket.AF_UNIX)
        wyjscie.connect(gniazdo)
    except OSError:
        klient.close()
        return
    threading.Thread(target=pompa, args=(klient, wyjscie), daemon=True).start()
    pompa(wyjscie, klient)


while True:
    polaczenie, _ = serwer.accept()
    threading.Thread(target=obsluz, args=(polaczenie,), daemon=True).start()
"""


async def _connect(host: str, port: int) -> tuple[asyncio.StreamReader, asyncio.StreamWriter]:
    """Funkcja nawiązuje połączenie z pierwszym publicznym adresem hosta — sprawdzonym przed
    połączeniem."""
    loop = asyncio.get_running_loop()
    try:
        addresses = await loop.getaddrinfo(host, port, type=socket.SOCK_STREAM)
    except OSError as error:
        raise Denial(f"nie znaleziono hosta {host}") from error
    public = [address for *_, address in addresses if network_policy.allowed(address[0])]
    if not public:
        raise Denial(
            f"{host} nie jest adresem publicznym — usługi i adresy serwera oraz sieci prywatne "
            f"są zablokowane"
        )
    last: OSError | None = None
    for address in public:
        try:
            return await asyncio.wait_for(
                asyncio.open_connection(address[0], address[1]), timeout=CONNECTION_TIME_S
            )
        except (OSError, TimeoutError) as error:
            last = error if isinstance(error, OSError) else OSError(str(error))
    raise Denial(f"nie udało się połączyć z {host}:{port}: {last}")


def _host_port(target: str, default: int) -> tuple[str, int]:
    """``host:port`` z żądania; nawiasy adresu IPv6 odpadają."""
    if target.startswith("["):
        host, _, rest = target[1:].partition("]")
        port = rest.removeprefix(":")
    else:
        host, _, port = target.rpartition(":") if target.count(":") == 1 else (target, "", "")
        if not host:
            host, port = target, ""
    return host, int(port) if port.isascii() and port.isdigit() else default


def _target(address: str, default: int) -> tuple[str, int]:
    """Cel żądania sprawdzony z listą portów — zanim pośrednik rozwiąże nazwę i się połączy."""
    host, port = _host_port(address, default)
    allowed = network_policy.allowed_ports()
    if port not in allowed:
        list_ = ", ".join(map(str, sorted(allowed))) or "żaden"
        raise Denial(f"port {port} jest zablokowany — pośrednik łączy tylko z portami: {list_}")
    return host, port


class NetworkProxy(ThreadedServer):
    """Klasa jest pośrednikiem na gnieździe uniksowym, działającym we własnym wątku na czas jednego
    programu."""

    name = "posrednik-sieci"

    def __init__(self, sock: Path) -> None:
        super().__init__(sock)
        self.connection = 0
        self.denials = 0

    def _before_start(self) -> None:
        # Reguły z ustawień i adresy interfejsów czytane przy starcie: błąd w ustawieniu widać
        # od razu w dzienniku, a pierwsze połączenie nie czeka na odczyt plików jądra.
        network_policy.own_addresses()
        network_policy.allowed_ports()

    def _after_stop(self) -> None:
        if self.denials:
            logger.warning(
                "Pośrednik sieci: odrzucono %s z %s połączeń", self.denials, self.connection
            )

    async def _handle(self, reader: asyncio.StreamReader, writer: asyncio.StreamWriter) -> None:
        self.connection += 1
        headers = await read_headers(reader)
        if headers is None:
            writer.close()
            return
        if len(headers) > MAX_HEADERS:
            await self._response(writer, 431, "Za długie nagłówki")
            return
        row, _, rest = headers.decode("latin-1").partition("\r\n")
        method, _, address = row.partition(" ")
        address, _, version = address.partition(" ")
        try:
            if method.upper() == "CONNECT":
                host, port = _target(address, 443)
                reader_target, writer_target = await _connect(host, port)
                writer.write(b"HTTP/1.1 200 Connection established\r\n\r\n")
                await writer.drain()
            elif address.lower().startswith("http://"):
                without_schema = address[len("http://") :]
                target, _, path = without_schema.partition("/")
                host, port = _target(target, 80)
                reader_target, writer_target = await _connect(host, port)
                writer_target.write(f"{method} /{path} {version}\r\n{rest}".encode("latin-1"))
                await writer_target.drain()
            else:
                await self._response(writer, 400, "Pośrednik obsługuje CONNECT i adresy http://")
                return
        except Denial as error:
            self.denials += 1
            await self._response(writer, 403, str(error))
            return
        await asyncio.gather(pump(reader, writer_target), pump(reader_target, writer))

    @staticmethod
    async def _response(writer: asyncio.StreamWriter, code: int, text: str) -> None:
        await respond(writer, code, text, "Odmowa")


class Join:
    """Klasa zapewnia wyjście do sieci jednego procesu w piaskownicy bez sieci hosta.

    Jedna droga dla procesu CLI agenta, terminala modułu Kod i ``run_program``:
    ``piaskownica.polecenie(…, posrednik=lacze)`` montuje katalog łącza do zapisu, dopisuje
    ``ZMIENNE`` i poprzedza program startem przekaźnika. Pośrednika otwiera się (``with`` albo
    ``otworz()``) przed startem piaskownicy, a zamyka po jej końcu; zamknięcie sprząta katalog
    łącza i jest bezpieczne także wtedy, gdy łącza nie otwarto.
    """

    def __init__(self, gateway: GatewayConfig | None = None) -> None:
        SOCKETS_DIRECTORY.mkdir(parents=True, exist_ok=True, mode=0o700)
        self.directory = Path(tempfile.mkdtemp(dir=SOCKETS_DIRECTORY))
        self.sock = self.directory / "s.sock"
        self._relay = self.directory / "przekaznik.py"
        self._relay.write_text(RELAY, encoding="utf-8")
        self._proxy = NetworkProxy(self.sock)
        # Relay bramy modeli (D2) słucha na drugim gnieździe katalogu łącza; w sandboxie wystawia
        # go drugi relay TCP na porcie GATEWAY_PORT.
        self.gateway = (
            ModelGateway(gateway, self.directory / "g.sock") if gateway is not None else None
        )
        self._closed = False

    @property
    def variables(self) -> dict[str, str]:
        """Funkcja zwraca zmienne procesu w sandboxie wskazujące relay sieci i relay bramy."""
        variables = dict(VARIABLES)
        if self.gateway is not None:
            variables.update(self.gateway.variables)
        return variables

    def command(self, command: list[str]) -> list[str]:
        """Polecenie, które w piaskownicy stawia przekaźnik i uruchamia program, gdy ten słucha.

        Czeka najwyżej 5 s; program dostaje argumenty bez zmian (``exec -- "$0" "$@"``), a
        przekaźnik pisze do ``/dev/null``, więc wyjście programu zostaje czyste. Ścieżki są
        bezwzględne, bo ``PATH`` piaskownicy zaczyna się od programów serwera.
        """
        relays = [(self.sock, PORT)]
        if self.gateway is not None and self.gateway.sock is not None:
            relays.append((self.gateway.sock, GATEWAY_PORT))
        start = "".join(
            f"/usr/bin/python3 -I -S {shlex.quote(str(self._relay))} "
            f"{shlex.quote(str(sock))} {port} >/dev/null 2>&1 & "
            f"for _ in {{1..100}}; do (exec 3<>/dev/tcp/127.0.0.1/{port}) 2>/dev/null && break; "
            "/usr/bin/sleep 0.05; done; "
            for sock, port in relays
        )
        return [SHELL, "-c", start + 'exec -- "$0" "$@"', *command]

    def open_(self) -> Join:
        """Uruchamia pośrednika — piaskownicę startuje się dopiero potem."""
        self._proxy.__enter__()
        if self.gateway is not None:
            self.gateway.__enter__()
        return self

    def close(self) -> None:
        """Zatrzymuje pośrednika i usuwa katalog łącza; kolejne wywołanie niczego nie robi."""
        if self._closed:
            return
        self._closed = True
        try:
            if self.gateway is not None:
                self.gateway.__exit__(None, None, None)
            self._proxy.__exit__(None, None, None)
        finally:
            shutil.rmtree(self.directory, ignore_errors=True)

    def __enter__(self) -> Self:
        return self.open_()

    def __exit__(self, *_: object) -> None:
        self.close()

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
