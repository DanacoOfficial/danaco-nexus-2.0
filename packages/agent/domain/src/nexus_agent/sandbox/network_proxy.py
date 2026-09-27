"""Pośrednik HTTP(S) dla programów w piaskownicy: internet tak, usługi serwera nie.

Właściciel ustalił 27 września 2026, że programy uruchamiane przez ``run_program`` mają mieć
wyjście do sieci. Samo ``--share-net`` wpuściłoby je jednak do przestrzeni sieciowej serwera,
a tam na pętli zwrotnej słuchają usługi bez uwierzytelnienia: baza, Qdrant, Valkey, API Nexusa
i sąsiednich projektów. Program jednego klienta dostałby drogę do danych wszystkich.

Dlatego piaskownica zostaje bez sieci, a ruch idzie przez ten pośrednik. Działa poza piaskownicą
na gnieździe uniksowym, przyjmuje ``CONNECT`` (HTTPS) i zwykłe żądania HTTP, sam rozwiązuje nazwę
i łączy się wyłącznie z adresem publicznym (``is_global``): pętla, sieci prywatne, adresy
lokalne łącza (w tym metadane chmury), CGNAT i adresy zarezerwowane dostają odmowę. Adres
sprawdzany jest po rozwiązaniu nazwy, a połączenie idzie do sprawdzonego adresu, więc podmiana
DNS między sprawdzeniem a połączeniem niczego nie daje.

W piaskownicy gniazdo wystawia ``PRZEKAZNIK`` pod ``127.0.0.1:3128``; programy biorą je ze
zmiennych ``HTTP_PROXY`` i ``HTTPS_PROXY``.
"""

from __future__ import annotations

import asyncio
import contextlib
import ipaddress
import logging
import socket
import threading
from pathlib import Path

logger = logging.getLogger(__name__)

PORT = 3128
CZAS_POLACZENIA_S = 20
CZAS_NAGLOWKOW_S = 30
MAX_NAGLOWKI = 64 * 1024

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


def dozwolony(adres: str) -> bool:
    """Czy wolno połączyć się z adresem IP: tylko adresy publiczne, bez rozgłoszeniowych."""
    try:
        ip = ipaddress.ip_address(adres.split("%", 1)[0])
    except ValueError:
        return False
    if isinstance(ip, ipaddress.IPv6Address) and ip.ipv4_mapped is not None:
        ip = ip.ipv4_mapped
    return ip.is_global and not ip.is_multicast


class Odmowa(Exception):
    """Cel poza zasięgiem piaskownicy (adres niepubliczny albo nierozwiązywalny)."""


async def _polacz(host: str, port: int) -> tuple[asyncio.StreamReader, asyncio.StreamWriter]:
    """Połączenie z pierwszym publicznym adresem hosta — sprawdzonym przed połączeniem."""
    petla = asyncio.get_running_loop()
    try:
        adresy = await petla.getaddrinfo(host, port, type=socket.SOCK_STREAM)
    except OSError as blad:
        raise Odmowa(f"nie znaleziono hosta {host}") from blad
    publiczne = [adres for *_, adres in adresy if dozwolony(adres[0])]
    if not publiczne:
        raise Odmowa(f"{host} nie jest adresem publicznym — usługi serwera i sieci prywatne są zablokowane")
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
    return host, int(port) if port.isdigit() else domyslny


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
                host, port = _host_port(adres, 443)
                cel_czytnik, cel_pisarz = await _polacz(host, port)
                pisarz.write(b"HTTP/1.1 200 Connection established\r\n\r\n")
                await pisarz.drain()
            elif adres.lower().startswith("http://"):
                bez_schematu = adres[len("http://") :]
                cel, _, sciezka = bez_schematu.partition("/")
                host, port = _host_port(cel, 80)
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
