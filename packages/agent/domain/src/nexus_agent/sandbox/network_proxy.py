"""Pośrednik HTTP(S) dla programów w piaskownicy: internet tak, usługi serwera nie.

Programy uruchamiane przez ``run_program`` mają wyjście do sieci. Samo ``--share-net`` wpuściłoby
je jednak do przestrzeni sieciowej serwera, a tam na pętli zwrotnej słuchają usługi bez
uwierzytelnienia: baza, Qdrant, Valkey, API Nexusa i sąsiednich projektów. Program jednego
klienta dostałby drogę do danych wszystkich.

Dlatego piaskownica zostaje bez sieci, a ruch idzie przez ten pośrednik — tą samą drogą
(``Lacze``) także proces CLI agenta i terminal modułu Kod. Pośrednik działa poza piaskownicą na
gnieździe uniksowym, przyjmuje ``CONNECT`` (HTTPS) i zwykłe żądania HTTP, sam rozwiązuje nazwę
i łączy się wyłącznie z adresem publicznym (``is_global``) na porcie z listy
(``NEXUS_PROXY_PORTS``, domyślnie 80 i 443). Pętla, sieci prywatne, adresy lokalne łącza
(w tym metadane chmury), CGNAT i adresy zarezerwowane dostają odmowę, a tak samo adresy samego
serwera (``NEXUS_PROXY_OWN_ADDRESSES`` i adresy interfejsów): są publiczne, a słuchają na
nich usługi otwarte na wszystkich adresach, m.in. poczta na 25, 465, 587 i 993. Adres sprawdzany
jest po rozwiązaniu nazwy, a połączenie idzie do sprawdzonego adresu, więc podmiana DNS między
sprawdzeniem a połączeniem niczego nie daje.

W piaskownicy gniazdo wystawia ``PRZEKAZNIK`` pod ``127.0.0.1:3128``; programy biorą je ze
zmiennych ``HTTP_PROXY`` i ``HTTPS_PROXY``.
"""

from __future__ import annotations

import asyncio
import contextlib
import functools
import ipaddress
import logging
import re
import shlex
import shutil
import socket
import tempfile
import threading
from pathlib import Path

from nexus_agent.config import get_settings

logger = logging.getLogger(__name__)

PORT = 3128
CONNECTION_TIME_S = 20
HEADERS_TIME_S = 30
MAX_HEADERS = 64 * 1024
#: Adres przekaźnika w piaskownicy — wartość zmiennych ``HTTP(S)_PROXY``.
ADDRESS = f"http://127.0.0.1:{PORT}"
#: Java zmiennych ``*_PROXY`` nie czyta: przekaźnik dostaje z właściwości systemowych. Maven — z tych
#: właściwości w ``MAVEN_OPTS`` i w transporcie ``wagon`` (domyślny transport Mavena 3.9 ich nie czyta),
#: Gradle — z ``systemProp.*`` w ``gradle.properties`` katalogu ``GRADLE_USER_HOME`` (wrapper i demon;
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
#: i Node od wersji 24 (``NODE_USE_ENV_PROXY``). Pętla zwrotna piaskownicy idzie wprost.
VARIABLES = {
    **dict.fromkeys(("HTTP_PROXY", "HTTPS_PROXY", "http_proxy", "https_proxy"), ADDRESS),
    **dict.fromkeys(("NO_PROXY", "no_proxy"), "localhost,127.0.0.1,::1"),
    "NODE_USE_ENV_PROXY": "1",
}
#: Gniazda pośrednika w krótkim katalogu: ścieżka gniazda uniksowego ma limit 108 bajtów,
#: a katalog zadania leży głęboko.
SOCKETS_DIRECTORY = Path(tempfile.gettempdir()) / "nexus-siec"
SHELL = "/usr/bin/bash"
#: Pliki jądra z adresami interfejsów hosta: IPv4 w drzewie tras, IPv6 w wykazie adresów.
FIB_TRIE = Path("/proc/net/fib_trie")
IF_INET6 = Path("/proc/net/if_inet6")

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


def ports(text: str) -> frozenset[int]:
    """Porty z ustawienia (``"80,443"``); wpis, który nie jest numerem portu, odpada z ostrzeżeniem."""
    result: set[int] = set()
    for entry in re.split(r"[\s,;]+", text.strip()):
        if re.fullmatch(r"[0-9]{1,5}", entry) and 0 < int(entry) < 65536:
            result.add(int(entry))
        elif entry:
            logger.warning("Pośrednik sieci: „%s” nie jest numerem portu — pomijam", entry)
    return frozenset(result)


def network(text: str) -> tuple[ipaddress.IPv4Network | ipaddress.IPv6Network, ...]:
    """Adresy i sieci z ustawienia (``"5.39.69.152, 2001:41d0:8:8798::/64"``)."""
    result: list[ipaddress.IPv4Network | ipaddress.IPv6Network] = []
    for entry in re.split(r"[\s,;]+", text.strip()):
        if not entry:
            continue
        try:
            result.append(ipaddress.ip_network(entry, strict=False))
        except ValueError:
            logger.warning("Pośrednik sieci: „%s” nie jest adresem ani siecią — pomijam", entry)
    return tuple(result)


def interface_addresses(
    fib_trie: Path = FIB_TRIE, if_inet6: Path = IF_INET6
) -> set[ipaddress.IPv4Address | ipaddress.IPv6Address]:
    """Publiczne adresy interfejsów hosta, odczytane z plików jądra (bez programu ``ip``).

    IPv4: w drzewie tras każdy adres przypisany hostowi ma wpis ``/32 host LOCAL`` pod wierszem
    ``|-- adres``. IPv6: pierwsza kolumna wykazu to adres zapisany 32 cyframi szesnastkowymi.
    Adresy niepubliczne odpadają — te odrzuca już ``is_global``.
    """
    addresses: set[ipaddress.IPv4Address | ipaddress.IPv6Address] = set()
    with contextlib.suppress(OSError):
        last = ""
        for row in fib_trie.read_text(encoding="ascii", errors="replace").splitlines():
            fields = row.split()
            if fields[:1] == ["|--"] and len(fields) > 1:
                last = fields[1]
            elif fields[:3] == ["/32", "host", "LOCAL"]:
                with contextlib.suppress(ValueError):
                    addresses.add(ipaddress.IPv4Address(last))
    with contextlib.suppress(OSError):
        for row in if_inet6.read_text(encoding="ascii", errors="replace").splitlines():
            fields = row.split()
            if fields and re.fullmatch(r"[0-9a-fA-F]{32}", fields[0]):
                addresses.add(ipaddress.IPv6Address(int(fields[0], 16)))
    return {address for address in addresses if address.is_global}


@functools.cache
def own_addresses() -> tuple[ipaddress.IPv4Network | ipaddress.IPv6Network, ...]:
    """Adresy samego serwera, do których pośrednik nie łączy — odczytane raz, przy starcie.

    Ustawienie ``NEXUS_PROXY_OWN_ADDRESSES`` podaje to, czego interfejsy nie pokazują
    w całości (np. całą pulę IPv6 serwera), a adresy interfejsów działają bez wpisywania
    adresu do konfiguracji — także po przeprowadzce na inny serwer.
    """
    own = (
        *network(get_settings().proxy_own_addresses),
        *(ipaddress.ip_network(address) for address in sorted(interface_addresses(), key=str)),
    )
    logger.info(
        "Pośrednik sieci: adresy serwera poza zasięgiem piaskownicy: %s",
        ", ".join(map(str, own)) or "brak",
    )
    return own


@functools.cache
def allowed_ports() -> frozenset[int]:
    """Porty z ustawienia ``NEXUS_PROXY_PORTS`` — odczytane raz, przy starcie."""
    return ports(get_settings().proxy_ports)


def allowed(address: str) -> bool:
    """Czy wolno połączyć się z adresem IP: publiczny, nie rozgłoszeniowy i nie adres serwera."""
    try:
        ip = ipaddress.ip_address(address.split("%", 1)[0])
    except ValueError:
        return False
    if isinstance(ip, ipaddress.IPv6Address) and ip.ipv4_mapped is not None:
        ip = ip.ipv4_mapped
    if not ip.is_global or ip.is_multicast:
        return False
    return not any(ip in network for network in own_addresses())


class Denial(Exception):
    """Cel poza zasięgiem piaskownicy (port spoza listy, adres niepubliczny albo nierozwiązywalny)."""


async def _connect(host: str, port: int) -> tuple[asyncio.StreamReader, asyncio.StreamWriter]:
    """Połączenie z pierwszym publicznym adresem hosta — sprawdzonym przed połączeniem."""
    loop = asyncio.get_running_loop()
    try:
        addresses = await loop.getaddrinfo(host, port, type=socket.SOCK_STREAM)
    except OSError as error:
        raise Denial(f"nie znaleziono hosta {host}") from error
    public = [address for *_, address in addresses if allowed(address[0])]
    if not public:
        raise Denial(
            f"{host} nie jest adresem publicznym — usługi i adresy serwera oraz sieci prywatne są zablokowane"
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
    allowed = allowed_ports()
    if port not in allowed:
        list_ = ", ".join(map(str, sorted(allowed))) or "żaden"
        raise Denial(f"port {port} jest zablokowany — pośrednik łączy tylko z portami: {list_}")
    return host, port


async def _pompa(source: asyncio.StreamReader, target: asyncio.StreamWriter) -> None:
    try:
        while data := await source.read(65536):
            target.write(data)
            await target.drain()
    except (ConnectionError, OSError):
        pass
    finally:
        with contextlib.suppress(Exception):
            target.close()


class NetworkProxy:
    """Pośrednik na gnieździe uniksowym, działający we własnym wątku na czas jednego programu."""

    def __init__(self, sock: Path) -> None:
        self.sock = sock
        self.connection = 0
        self.denials = 0
        self._loop: asyncio.AbstractEventLoop | None = None
        self._watek: threading.Thread | None = None
        self._ready = threading.Event()

    def __enter__(self) -> NetworkProxy:
        # Reguły z ustawień i adresy interfejsów czytane przy starcie: błąd w ustawieniu widać
        # od razu w dzienniku, a pierwsze połączenie nie czeka na odczyt plików jądra.
        own_addresses()
        allowed_ports()
        self._watek = threading.Thread(target=self._start, name="posrednik-sieci", daemon=True)
        self._watek.start()
        if not self._ready.wait(timeout=10):
            raise OSError("pośrednik sieci nie wystartował")
        return self

    def __exit__(self, *_: object) -> None:
        if self._loop is not None:
            self._loop.call_soon_threadsafe(self._loop.stop)
        if self._watek is not None:
            self._watek.join(timeout=10)
        with contextlib.suppress(FileNotFoundError):
            self.sock.unlink()
        if self.denials:
            logger.warning("Pośrednik sieci: odrzucono %s z %s połączeń", self.denials, self.connection)

    def _start(self) -> None:
        self._loop = asyncio.new_event_loop()
        asyncio.set_event_loop(self._loop)
        server = self._loop.run_until_complete(asyncio.start_unix_server(self._obsluz, path=str(self.sock)))
        self.sock.chmod(0o600)
        self._ready.set()
        try:
            self._loop.run_forever()
        finally:
            server.close()
            for task in asyncio.all_tasks(self._loop):
                task.cancel()
            with contextlib.suppress(Exception):
                self._loop.run_until_complete(asyncio.sleep(0))
            self._loop.close()

    async def _obsluz(self, reader: asyncio.StreamReader, writer: asyncio.StreamWriter) -> None:
        self.connection += 1
        try:
            headers = await asyncio.wait_for(reader.readuntil(b"\r\n\r\n"), timeout=HEADERS_TIME_S)
        except (asyncio.IncompleteReadError, asyncio.LimitOverrunError, TimeoutError, ConnectionError):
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
        await asyncio.gather(_pompa(reader, writer_target), _pompa(reader_target, writer))

    @staticmethod
    async def _response(writer: asyncio.StreamWriter, code: int, text: str) -> None:
        content = (text + "\n").encode("utf-8")
        writer.write(
            f"HTTP/1.1 {code} Odmowa\r\nContent-Type: text/plain; charset=utf-8\r\n"
            f"Content-Length: {len(content)}\r\nConnection: close\r\n\r\n".encode("latin-1")
            + content
        )
        with contextlib.suppress(Exception):
            await writer.drain()
            writer.close()


class Join:
    """Wyjście do sieci jednego procesu w piaskownicy bez sieci hosta.

    Jedna droga dla procesu CLI agenta, terminala modułu Kod i ``run_program``:
    ``piaskownica.polecenie(…, posrednik=lacze)`` montuje katalog łącza do zapisu, dopisuje
    ``ZMIENNE`` i poprzedza program startem przekaźnika. Pośrednika otwiera się (``with`` albo
    ``otworz()``) przed startem piaskownicy, a zamyka po jej końcu; zamknięcie sprząta katalog
    łącza i jest bezpieczne także wtedy, gdy łącza nie otwarto.
    """

    def __init__(self) -> None:
        SOCKETS_DIRECTORY.mkdir(parents=True, exist_ok=True, mode=0o700)
        self.directory = Path(tempfile.mkdtemp(dir=SOCKETS_DIRECTORY))
        self.sock = self.directory / "s.sock"
        self._relay = self.directory / "przekaznik.py"
        self._relay.write_text(RELAY, encoding="utf-8")
        self._proxy = NetworkProxy(self.sock)
        self._closed = False

    @property
    def variables(self) -> dict[str, str]:
        """Zmienne procesu w piaskownicy wskazujące przekaźnik."""
        return dict(VARIABLES)

    def command(self, command: list[str]) -> list[str]:
        """Polecenie, które w piaskownicy stawia przekaźnik i uruchamia program, gdy ten słucha.

        Czeka najwyżej 5 s; program dostaje argumenty bez zmian (``exec -- "$0" "$@"``), a przekaźnik
        pisze do ``/dev/null``, więc wyjście programu zostaje czyste. Ścieżki są bezwzględne,
        bo ``PATH`` piaskownicy zaczyna się od programów serwera.
        """
        start = (
            f"/usr/bin/python3 -I -S {shlex.quote(str(self._relay))} "
            f"{shlex.quote(str(self.sock))} {PORT} >/dev/null 2>&1 & "
            f"for _ in {{1..100}}; do (exec 3<>/dev/tcp/127.0.0.1/{PORT}) 2>/dev/null && break; "
            "/usr/bin/sleep 0.05; done; "
            'exec -- "$0" "$@"'
        )
        return [SHELL, "-c", start, *command]

    def open_(self) -> Join:
        """Uruchamia pośrednika — piaskownicę startuje się dopiero potem."""
        self._proxy.__enter__()
        return self

    def close(self) -> None:
        """Zatrzymuje pośrednika i usuwa katalog łącza; kolejne wywołanie niczego nie robi."""
        if self._closed:
            return
        self._closed = True
        try:
            self._proxy.__exit__(None, None, None)
        finally:
            shutil.rmtree(self.directory, ignore_errors=True)

    def __enter__(self) -> Join:
        return self.open_()

    def __exit__(self, *_: object) -> None:
        self.close()
