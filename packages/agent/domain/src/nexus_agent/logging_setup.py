"""Konfiguracja dziennika zdarzeń: konsola (journald) i plik z rotacją — bez pełnych adresów e-mail.

Dziennik aplikacji czyta każdy, kto diagnozuje serwer, a pliki i journald żyją dłużej niż
sprawa, której dotyczą. Adres e-mail klienta nie jest w nim potrzebny: wpis podaje identyfikator
skrzynki albo konta (wystarcza do odnalezienia rekordu w bazie) i adres w postaci ``j***@firma.pl``
— domena zostaje, bo pomaga w diagnostyce poczty. Miejsca, które piszą o skrzynkach i poczcie,
maskują adresy same (``maskuj_adres``, ``bez_adresow``); formatowanie wpisów maskuje dodatkowo
wszystko, co przeszło inną drogą, także ślad wyjątku (komunikaty serwera SMTP i błędy bazy danych
powtarzają adresy odbiorców).
"""

from __future__ import annotations

import logging
import re
import time
import traceback
from datetime import date
from logging.handlers import RotatingFileHandler
from pathlib import Path

LOG_FORMAT = "%(asctime)s | %(levelname)-8s | %(name)s | %(message)s"
NOISY_LOGGERS = ("httpx", "httpcore", "urllib3", "PIL", "multipart", "qdrant_client")

#: Adres e-mail w dowolnym tekście. Ostatni człon domeny z samych liter (albo ``xn--``), żeby
#: ``pakiet@1.2.3`` nie wyglądał jak adres. Część lokalna zaczyna się literą albo cyfrą i nie ma
#: znaków adresu URL (``=``, ``/``, ``?``): ``?email=jan@firma.pl`` i ``'jan@firma.pl'`` (zapis
#: parametrów zapytania w błędzie bazy danych) zachowują nazwę parametru i cudzysłów.
ADRES_EMAIL = re.compile(r"\w[\w.+'-]*@(?:[\w-]+\.)+(?:[^\W\d_]{2,}|xn--[\w-]+)\b")


def maskuj_adres(adres: str) -> str:
    """``jan.kowalski@firma.pl`` → ``j***@firma.pl``; tekst bez części lokalnej albo domeny → ``***``."""
    lokalna, malpa, domena = (adres or "").strip().rpartition("@")
    if not malpa or not lokalna or not domena:
        return "***"
    return f"{lokalna[0]}***@{domena}"


def bez_adresow(tekst: object) -> str:
    """Tekst (błąd serwera poczty, wyjątek) z każdym adresem e-mail zamaskowanym."""
    return ADRES_EMAIL.sub(lambda trafienie: maskuj_adres(trafienie.group(0)), str(tekst))


def slad_bez_adresow(blad: BaseException) -> str:
    """Ślad wyjątku (wpis wieloliniowy) z zamaskowanymi adresami — zamiast ``logger.exception``."""
    return bez_adresow("".join(traceback.format_exception(blad)).rstrip())


class FormatBezAdresow(logging.Formatter):
    """Wpis dziennika z zamaskowanymi adresami e-mail — także w śladzie wyjątku."""

    def format(self, record: logging.LogRecord) -> str:
        return bez_adresow(super().format(record))


def plik_dobowy(directory: Path, name: str, dni: int) -> Path:
    """Plik dziennika bieżącej doby ``<name>-RRRR-MM-DD.log``; starsze niż ``dni`` dni znikają.

    Procesy uruchamiane wielokrotnie równolegle (serwer MCP — jeden na zadanie agenta) nie mogą
    rotować wspólnego pliku: każdy przenosiłby go spod pozostałych. Plik na dobę rośnie tylko
    o dopiski, a sprzątanie po czasie zmiany pliku jest odporne na wyścig (brak pliku to nie błąd).
    """
    granica = time.time() - dni * 86_400
    for stary in directory.glob(f"{name}-*.log"):
        try:
            if stary.stat().st_mtime < granica:
                stary.unlink(missing_ok=True)
        except OSError:
            continue
    return directory / f"{name}-{date.today().isoformat()}.log"


def configure_logging(
    directory: Path,
    name: str,
    level: int = logging.INFO,
    console: bool = True,
    rotate: bool = True,
    dni: int = 0,
) -> None:
    """Kieruje logi na standardowe wyjście błędów i do pliku ``<name>.log``.

    Plik jest rotowany (5 × 10 MB) tylko w procesach długotrwałych. Procesy uruchamiane
    wielokrotnie równolegle (serwer MCP) dopisują bez rotacji; z ``dni`` > 0 — do pliku dobowego
    ``<name>-RRRR-MM-DD.log``, a pliki starsze niż ``dni`` dni są usuwane (``plik_dobowy``).
    """
    directory.mkdir(parents=True, exist_ok=True)
    formatter = FormatBezAdresow(LOG_FORMAT)
    root = logging.getLogger()
    root.handlers.clear()
    if console:
        stream = logging.StreamHandler()
        stream.setFormatter(formatter)
        root.addHandler(stream)
    file_handler: logging.Handler = (
        RotatingFileHandler(
            directory / f"{name}.log", maxBytes=10 * 1024 * 1024, backupCount=5, encoding="utf-8"
        )
        if rotate
        else logging.FileHandler(
            plik_dobowy(directory, name, dni) if dni > 0 else directory / f"{name}.log", encoding="utf-8"
        )
    )
    file_handler.setFormatter(formatter)
    root.addHandler(file_handler)
    root.setLevel(level)
    for noisy in NOISY_LOGGERS:
        logging.getLogger(noisy).setLevel(logging.WARNING)


#: Wartości parametrów zapytania, które są poświadczeniami (kod autoryzacji, tokeny OIDC).
_TOKEN_W_ADRESIE = re.compile(r"([?&](?:code|id_token_hint|refresh_token|access_token|token)=)[^&\s]*")


class FiltrTokenowWAdresach(logging.Filter):
    """Maskuje poświadczenia w adresach dziennika dostępu serwera (``uvicorn.access``)."""

    def filter(self, record: logging.LogRecord) -> bool:
        if isinstance(record.args, tuple):
            record.args = tuple(
                _TOKEN_W_ADRESIE.sub(r"\1***", wartosc) if isinstance(wartosc, str) else wartosc
                for wartosc in record.args
            )
        return True


def maskuj_tokeny_w_dzienniku_dostepu() -> None:
    """Dodaje ``FiltrTokenowWAdresach`` do dziennika dostępu uvicorn (raz na proces)."""
    dziennik = logging.getLogger("uvicorn.access")
    if not any(isinstance(filtr, FiltrTokenowWAdresach) for filtr in dziennik.filters):
        dziennik.addFilter(FiltrTokenowWAdresach())
