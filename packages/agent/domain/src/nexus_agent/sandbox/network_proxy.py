"""Pośrednik HTTP(S) dla programów w piaskownicy: internet tak, usługi serwera nie.

Programy uruchamiane przez ``run_program`` mają wyjście do sieci. Samo ``--share-net`` wpuściłoby
je jednak do przestrzeni sieciowej serwera, a tam na pętli zwrotnej słuchają usługi bez
uwierzytelnienia: baza, Qdrant, Valkey, API Nexusa i sąsiednich projektów. Program jednego
klienta dostałby drogę do danych wszystkich.

Dlatego piaskownica zostaje bez sieci, a ruch idzie przez ten pośrednik — tą samą drogą
(``Lacze``) także proces CLI agenta i terminal modułu Kod. Pośrednik działa poza piaskownicą na
gnieździe uniksowym, przyjmuje ``CONNECT`` (HTTPS) i zwykłe żądania HTTP, sam rozwiązuje nazwę
i łączy się wyłącznie z adresem publicznym (``is_global``) na porcie z listy
(``NEXUS_POSREDNIK_PORTY``, domyślnie 80 i 443). Pętla, sieci prywatne, adresy lokalne łącza
(w tym metadane chmury), CGNAT i adresy zarezerwowane dostają odmowę, a tak samo adresy samego
serwera (``NEXUS_POSREDNIK_ADRESY_WLASNE`` i adresy interfejsów): są publiczne, a słuchają na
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

from nexus.config import get_settings

logger = logging.getLogger(__name__)

PORT = 3128
CZAS_POLACZENIA_S = 20
CZAS_NAGLOWKOW_S = 30
MAX_NAGLOWKI = 64 * 1024
#: Adres przekaźnika w piaskownicy — wartość zmiennych ``HTTP(S)_PROXY``.
ADRES = f"http://127.0.0.1:{PORT}"
#: Java zmiennych ``*_PROXY`` nie czyta: przekaźnik dostaje z właściwości systemowych. Maven — z tych
#: właściwości w ``MAVEN_OPTS`` i w transporcie ``wagon`` (domyślny transport Mavena 3.9 ich nie czyta),
#: Gradle — z ``systemProp.*`` w ``gradle.properties`` katalogu ``GRADLE_USER_HOME`` (wrapper i demon;
#: ``piaskownica.ustawienia_gradle``). Bez tego ``flutter build appbundle`` kończył się
#: ``UnknownHostException: services.gradle.org``. Nie przez ``JDK_JAVA_OPTIONS``: launcher wypisuje
#: wtedy przy każdym uruchomieniu uwagę na standardowe wyjście błędów (``java -version``).
WLASCIWOSCI_JAVY = {
    "http.proxyHost": "127.0.0.1",
    "http.proxyPort": str(PORT),
    "https.proxyHost": "127.0.0.1",
    "https.proxyPort": str(PORT),
    "http.nonProxyHosts": "localhost|127.0.0.1",
}
MAVEN_PRZEZ_POSREDNIKA = " ".join(
    [
        *(f"-D{nazwa}={wartosc}" for nazwa, wartosc in WLASCIWOSCI_JAVY.items()),
        "-Dmaven.resolver.transport=wagon",
    ]
)
#: Zmienne, z których programy w piaskownicy biorą przekaźnik: Claude Code, curl, git, pip, npm
#: i Node od wersji 24 (``NODE_USE_ENV_PROXY``). Pętla zwrotna piaskownicy idzie wprost.
ZMIENNE = {
    **dict.fromkeys(("HTTP_PROXY", "HTTPS_PROXY", "http_proxy", "https_proxy"), ADRES),
    **dict.fromkeys(("NO_PROXY", "no_proxy"), "localhost,127.0.0.1,::1"),
    "NODE_USE_ENV_PROXY": "1",
}
#: Gniazda pośrednika w krótkim katalogu: ścieżka gniazda uniksowego ma limit 108 bajtów,
#: a katalog zadania leży głęboko.
KATALOG_GNIAZD = Path(tempfile.gettempdir()) / "nexus-siec"
POWLOKA = "/usr/bin/bash"
#: Pliki jądra z adresami interfejsów hosta: IPv4 w drzewie tras, IPv6 w wykazie adresów.
FIB_TRIE = Path("/proc/net/fib_trie")
IF_INET6 = Path("/proc/net/if_inet6")

#: Przekaźnik uruchamiany w piaskownicy systemowym ``python3``: łączy ``127.0.0.1:PORT``
#: z gniazdem pośrednika. Bez własnej logiki — decyzje zapadają poza piaskownicą.
PRZEKAZNIK = """\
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


def porty(tekst: str) -> frozenset[int]:
    """Porty z ustawienia (``"80,443"``); wpis, który nie jest numerem portu, odpada z ostrzeżeniem."""
    wynik: set[int] = set()
    for wpis in re.split(r"[\s,;]+", tekst.strip()):
        if re.fullmatch(r"[0-9]{1,5}", wpis) and 0 < int(wpis) < 65536:
            wynik.add(int(wpis))
        elif wpis:
            logger.warning("Pośrednik sieci: „%s” nie jest numerem portu — pomijam", wpis)
    return frozenset(wynik)


def sieci(tekst: str) -> tuple[ipaddress.IPv4Network | ipaddress.IPv6Network, ...]:
    """Adresy i sieci z ustawienia (``"5.39.69.152, 2001:41d0:8:8798::/64"``)."""
    wynik: list[ipaddress.IPv4Network | ipaddress.IPv6Network] = []
    for wpis in re.split(r"[\s,;]+", tekst.strip()):
        if not wpis:
            continue
        try:
            wynik.append(ipaddress.ip_network(wpis, strict=False))
        except ValueError:
            logger.warning("Pośrednik sieci: „%s” nie jest adresem ani siecią — pomijam", wpis)
    return tuple(wynik)


def adresy_interfejsow(
    fib_trie: Path = FIB_TRIE, if_inet6: Path = IF_INET6
) -> set[ipaddress.IPv4Address | ipaddress.IPv6Address]:
    """Publiczne adresy interfejsów hosta, odczytane z plików jądra (bez programu ``ip``).

    IPv4: w drzewie tras każdy adres przypisany hostowi ma wpis ``/32 host LOCAL`` pod wierszem
    ``|-- adres``. IPv6: pierwsza kolumna wykazu to adres zapisany 32 cyframi szesnastkowymi.
    Adresy niepubliczne odpadają — te odrzuca już ``is_global``.
    """
    adresy: set[ipaddress.IPv4Address | ipaddress.IPv6Address] = set()
    with contextlib.suppress(OSError):
        ostatni = ""
        for wiersz in fib_trie.read_text(encoding="ascii", errors="replace").splitlines():
            pola = wiersz.split()
            if pola[:1] == ["|--"] and len(pola) > 1:
                ostatni = pola[1]
            elif pola[:3] == ["/32", "host", "LOCAL"]:
                with contextlib.suppress(ValueError):
                    adresy.add(ipaddress.IPv4Address(ostatni))
    with contextlib.suppress(OSError):
        for wiersz in if_inet6.read_text(encoding="ascii", errors="replace").splitlines():
            pola = wiersz.split()
            if pola and re.fullmatch(r"[0-9a-fA-F]{32}", pola[0]):
                adresy.add(ipaddress.IPv6Address(int(pola[0], 16)))
    return {adres for adres in adresy if adres.is_global}


@functools.cache
def adresy_wlasne() -> tuple[ipaddress.IPv4Network | ipaddress.IPv6Network, ...]:
    """Adresy samego serwera, do których pośrednik nie łączy — odczytane raz, przy starcie.

    Ustawienie ``NEXUS_POSREDNIK_ADRESY_WLASNE`` podaje to, czego interfejsy nie pokazują
    w całości (np. całą pulę IPv6 serwera), a adresy interfejsów działają bez wpisywania
    adresu do konfiguracji — także po przeprowadzce na inny serwer.
    """
    wlasne = (
        *sieci(get_settings().posrednik_adresy_wlasne),
        *(ipaddress.ip_network(adres) for adres in sorted(adresy_interfejsow(), key=str)),
    )
    logger.info(
        "Pośrednik sieci: adresy serwera poza zasięgiem piaskownicy: %s",
        ", ".join(map(str, wlasne)) or "brak",
    )
    return wlasne


@functools.cache
def porty_dozwolone() -> frozenset[int]:
    """Porty z ustawienia ``NEXUS_POSREDNIK_PORTY`` — odczytane raz, przy starcie."""
    return porty(get_settings().posrednik_porty)


def dozwolony(adres: str) -> bool:
    """Czy wolno połączyć się z adresem IP: publiczny, nie rozgłoszeniowy i nie adres serwera."""
    try:
        ip = ipaddress.ip_address(adres.split("%", 1)[0])
    except ValueError:
        return False
    if isinstance(ip, ipaddress.IPv6Address) and ip.ipv4_mapped is not None:
        ip = ip.ipv4_mapped
    if not ip.is_global or ip.is_multicast:
        return False
    return not any(ip in siec for siec in adresy_wlasne())


class Odmowa(Exception):
    """Cel poza zasięgiem piaskownicy (port spoza listy, adres niepubliczny albo nierozwiązywalny)."""


async def _polacz(host: str, port: int) -> tuple[asyncio.StreamReader, asyncio.StreamWriter]:
    """Połączenie z pierwszym publicznym adresem hosta — sprawdzonym przed połączeniem."""
    petla = asyncio.get_running_loop()
    try:
        adresy = await petla.getaddrinfo(host, port, type=socket.SOCK_STREAM)
    except OSError as blad:
        raise Odmowa(f"nie znaleziono hosta {host}") from blad
    publiczne = [adres for *_, adres in adresy if dozwolony(adres[0])]
    if not publiczne:
        raise Odmowa(
            f"{host} nie jest adresem publicznym — usługi i adresy serwera oraz sieci prywatne są zablokowane"
        )
    ostatni: OSError | None = None
    for adres in publiczne:
        try:
            return await asyncio.wait_for(
                asyncio.open_connection(adres[0], adres[1]), timeout=CZAS_POLACZENIA_S
            )
        except (OSError, TimeoutError) as blad:
            ostatni = blad if isinstance(blad, OSError) else OSError(str(blad))
    raise Odmowa(f"nie udało się połączyć z {host}:{port}: {ostatni}")


def _host_port(cel: str, domyslny: int) -> tuple[str, int]:
    """``host:port`` z żądania; nawiasy adresu IPv6 odpadają."""
    if cel.startswith("["):
        host, _, reszta = cel[1:].partition("]")
        port = reszta.removeprefix(":")
    else:
        host, _, port = cel.rpartition(":") if cel.count(":") == 1 else (cel, "", "")
        if not host:
            host, port = cel, ""
    return host, int(port) if port.isascii() and port.isdigit() else domyslny


def _cel(adres: str, domyslny: int) -> tuple[str, int]:
    """Cel żądania sprawdzony z listą portów — zanim pośrednik rozwiąże nazwę i się połączy."""
    host, port = _host_port(adres, domyslny)
    dozwolone = porty_dozwolone()
    if port not in dozwolone:
        lista = ", ".join(map(str, sorted(dozwolone))) or "żaden"
        raise Odmowa(f"port {port} jest zablokowany — pośrednik łączy tylko z portami: {lista}")
    return host, port


async def _pompa(zrodlo: asyncio.StreamReader, cel: asyncio.StreamWriter) -> None:
    try:
        while dane := await zrodlo.read(65536):
            cel.write(dane)
            await cel.drain()
    except (ConnectionError, OSError):
        pass
    finally:
        with contextlib.suppress(Exception):
            cel.close()


class PosrednikSieci:
    """Pośrednik na gnieździe uniksowym, działający we własnym wątku na czas jednego programu."""

    def __init__(self, gniazdo: Path) -> None:
        self.gniazdo = gniazdo
        self.polaczen = 0
        self.odmow = 0
        self._petla: asyncio.AbstractEventLoop | None = None
        self._watek: threading.Thread | None = None
        self._gotowy = threading.Event()

    def __enter__(self) -> PosrednikSieci:
        # Reguły z ustawień i adresy interfejsów czytane przy starcie: błąd w ustawieniu widać
        # od razu w dzienniku, a pierwsze połączenie nie czeka na odczyt plików jądra.
        adresy_wlasne()
        porty_dozwolone()
        self._watek = threading.Thread(target=self._uruchom, name="posrednik-sieci", daemon=True)
        self._watek.start()
        if not self._gotowy.wait(timeout=10):
            raise OSError("pośrednik sieci nie wystartował")
        return self

    def __exit__(self, *_: object) -> None:
        if self._petla is not None:
            self._petla.call_soon_threadsafe(self._petla.stop)
        if self._watek is not None:
            self._watek.join(timeout=10)
        with contextlib.suppress(FileNotFoundError):
            self.gniazdo.unlink()
        if self.odmow:
            logger.warning("Pośrednik sieci: odrzucono %s z %s połączeń", self.odmow, self.polaczen)

    def _uruchom(self) -> None:
        self._petla = asyncio.new_event_loop()
        asyncio.set_event_loop(self._petla)
        serwer = self._petla.run_until_complete(
            asyncio.start_unix_server(self._obsluz, path=str(self.gniazdo))
        )
        self.gniazdo.chmod(0o600)
        self._gotowy.set()
        try:
            self._petla.run_forever()
        finally:
            serwer.close()
            for zadanie in asyncio.all_tasks(self._petla):
                zadanie.cancel()
            with contextlib.suppress(Exception):
                self._petla.run_until_complete(asyncio.sleep(0))
            self._petla.close()

    async def _obsluz(self, czytnik: asyncio.StreamReader, pisarz: asyncio.StreamWriter) -> None:
        self.polaczen += 1
        try:
            naglowki = await asyncio.wait_for(czytnik.readuntil(b"\r\n\r\n"), timeout=CZAS_NAGLOWKOW_S)
        except (asyncio.IncompleteReadError, asyncio.LimitOverrunError, TimeoutError, ConnectionError):
            pisarz.close()
            return
        if len(naglowki) > MAX_NAGLOWKI:
            await self._odpowiedz(pisarz, 431, "Za długie nagłówki")
            return
        wiersz, _, reszta = naglowki.decode("latin-1").partition("\r\n")
        metoda, _, adres = wiersz.partition(" ")
        adres, _, wersja = adres.partition(" ")
        try:
            if metoda.upper() == "CONNECT":
                host, port = _cel(adres, 443)
                cel_czytnik, cel_pisarz = await _polacz(host, port)
                pisarz.write(b"HTTP/1.1 200 Connection established\r\n\r\n")
                await pisarz.drain()
            elif adres.lower().startswith("http://"):
                bez_schematu = adres[len("http://") :]
                cel, _, sciezka = bez_schematu.partition("/")
                host, port = _cel(cel, 80)
                cel_czytnik, cel_pisarz = await _polacz(host, port)
                cel_pisarz.write(f"{metoda} /{sciezka} {wersja}\r\n{reszta}".encode("latin-1"))
                await cel_pisarz.drain()
            else:
                await self._odpowiedz(pisarz, 400, "Pośrednik obsługuje CONNECT i adresy http://")
                return
        except Odmowa as blad:
            self.odmow += 1
            await self._odpowiedz(pisarz, 403, str(blad))
            return
        await asyncio.gather(_pompa(czytnik, cel_pisarz), _pompa(cel_czytnik, pisarz))

    @staticmethod
    async def _odpowiedz(pisarz: asyncio.StreamWriter, kod: int, tekst: str) -> None:
        tresc = (tekst + "\n").encode("utf-8")
        pisarz.write(
            f"HTTP/1.1 {kod} Odmowa\r\nContent-Type: text/plain; charset=utf-8\r\n"
            f"Content-Length: {len(tresc)}\r\nConnection: close\r\n\r\n".encode("latin-1")
            + tresc
        )
        with contextlib.suppress(Exception):
            await pisarz.drain()
            pisarz.close()


class Lacze:
    """Wyjście do sieci jednego procesu w piaskownicy bez sieci hosta.

    Jedna droga dla procesu CLI agenta, terminala modułu Kod i ``run_program``:
    ``piaskownica.polecenie(…, posrednik=lacze)`` montuje katalog łącza do zapisu, dopisuje
    ``ZMIENNE`` i poprzedza program startem przekaźnika. Pośrednika otwiera się (``with`` albo
    ``otworz()``) przed startem piaskownicy, a zamyka po jej końcu; zamknięcie sprząta katalog
    łącza i jest bezpieczne także wtedy, gdy łącza nie otwarto.
    """

    def __init__(self) -> None:
        KATALOG_GNIAZD.mkdir(parents=True, exist_ok=True, mode=0o700)
        self.katalog = Path(tempfile.mkdtemp(dir=KATALOG_GNIAZD))
        self.gniazdo = self.katalog / "s.sock"
        self._przekaznik = self.katalog / "przekaznik.py"
        self._przekaznik.write_text(PRZEKAZNIK, encoding="utf-8")
        self._posrednik = PosrednikSieci(self.gniazdo)
        self._zamkniete = False

    @property
    def zmienne(self) -> dict[str, str]:
        """Zmienne procesu w piaskownicy wskazujące przekaźnik."""
        return dict(ZMIENNE)

    def polecenie(self, polecenie: list[str]) -> list[str]:
        """Polecenie, które w piaskownicy stawia przekaźnik i uruchamia program, gdy ten słucha.

        Czeka najwyżej 5 s; program dostaje argumenty bez zmian (``exec -- "$0" "$@"``), a przekaźnik
        pisze do ``/dev/null``, więc wyjście programu zostaje czyste. Ścieżki są bezwzględne,
        bo ``PATH`` piaskownicy zaczyna się od programów serwera.
        """
        start = (
            f"/usr/bin/python3 -I -S {shlex.quote(str(self._przekaznik))} "
            f"{shlex.quote(str(self.gniazdo))} {PORT} >/dev/null 2>&1 & "
            f"for _ in {{1..100}}; do (exec 3<>/dev/tcp/127.0.0.1/{PORT}) 2>/dev/null && break; "
            "/usr/bin/sleep 0.05; done; "
            'exec -- "$0" "$@"'
        )
        return [POWLOKA, "-c", start, *polecenie]

    def otworz(self) -> Lacze:
        """Uruchamia pośrednika — piaskownicę startuje się dopiero potem."""
        self._posrednik.__enter__()
        return self

    def zamknij(self) -> None:
        """Zatrzymuje pośrednika i usuwa katalog łącza; kolejne wywołanie niczego nie robi."""
        if self._zamkniete:
            return
        self._zamkniete = True
        try:
            self._posrednik.__exit__(None, None, None)
        finally:
            shutil.rmtree(self.katalog, ignore_errors=True)

    def __enter__(self) -> Lacze:
        return self.otworz()

    def __exit__(self, *_: object) -> None:
        self.zamknij()
