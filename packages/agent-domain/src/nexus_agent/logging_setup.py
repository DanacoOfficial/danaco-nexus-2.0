# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/agent-domain/src/nexus_agent/logging_setup.py
# Responsibility:   Implements logging_setup.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl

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

#: Wzorzec wykrywa adres e-mail w dowolnym tekście. Ostatni człon domeny z samych liter (albo
#: ``xn--``), żeby
#: ``pakiet@1.2.3`` nie wyglądał jak adres. Część lokalna zaczyna się literą albo cyfrą i nie ma
#: znaków adresu URL (``=``, ``/``, ``?``): ``?email=jan@firma.pl`` i ``'jan@firma.pl'`` (zapis
#: parametrów zapytania w błędzie bazy danych) zachowują nazwę parametru i cudzysłów.
EMAIL_ADDRESS = re.compile(r"\w[\w.+'-]*@(?:[\w-]+\.)+(?:[^\W\d_]{2,}|xn--[\w-]+)\b")


def mask_address(address: str) -> str:
    """Funkcja maskuje adres: ``jan.kowalski@firma.pl`` daje ``j***@firma.pl``, a tekst bez części
    lokalnej albo domeny daje ``***``."""
    local, at_sign, domain = (address or "").strip().rpartition("@")
    if not at_sign or not local or not domain:
        return "***"
    return f"{local[0]}***@{domain}"


def without_address(text: object) -> str:
    """Funkcja zwraca tekst (błąd serwera poczty, wyjątek) z każdym adresem e-mail zamaskowanym."""
    return EMAIL_ADDRESS.sub(lambda hit: mask_address(hit.group(0)), str(text))


def trace_without_addresses(error: BaseException) -> str:
    """Funkcja zapisuje ślad wyjątku (wpis wieloliniowy) z zamaskowanymi adresami — zamiast
    ``logger.exception``."""
    return without_address("".join(traceback.format_exception(error)).rstrip())


class FormatWithoutAddress(logging.Formatter):
    """Funkcja zapisuje wpis dziennika z zamaskowanymi adresami e-mail — także w śladzie wyjątku."""

    def format(self, record: logging.LogRecord) -> str:
        return without_address(super().format(record))


def daily_file(directory: Path, name: str, days: int) -> Path:
    """Plik dziennika bieżącej doby ``<name>-RRRR-MM-DD.log``; starsze niż ``dni`` dni znikają.

    Procesy uruchamiane wielokrotnie równolegle (serwer MCP — jeden na zadanie agenta) nie mogą
    rotować wspólnego pliku: każdy przenosiłby go spod pozostałych. Plik na dobę rośnie tylko
    o dopiski, a sprzątanie po czasie zmiany pliku jest odporne na wyścig (brak pliku to nie błąd).
    """
    boundary = time.time() - days * 86_400
    for old in directory.glob(f"{name}-*.log"):
        try:
            if old.stat().st_mtime < boundary:
                old.unlink(missing_ok=True)
        except OSError:
            continue
    return directory / f"{name}-{date.today().isoformat()}.log"


def configure_logging(
    directory: Path,
    name: str,
    level: int = logging.INFO,
    console: bool = True,
    rotate: bool = True,
    days: int = 0,
) -> None:
    """Kieruje logi na standardowe wyjście błędów i do pliku ``<name>.log``.

    Plik jest rotowany (5 × 10 MB) tylko w procesach długotrwałych. Procesy uruchamiane
    wielokrotnie równolegle (serwer MCP) dopisują bez rotacji; z ``dni`` > 0 — do pliku dobowego
    ``<name>-RRRR-MM-DD.log``, a pliki starsze niż ``dni`` dni są usuwane (``plik_dobowy``).
    """
    directory.mkdir(parents=True, exist_ok=True)
    formatter = FormatWithoutAddress(LOG_FORMAT)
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
            daily_file(directory, name, days) if days > 0 else directory / f"{name}.log",
            encoding="utf-8",
        )
    )
    file_handler.setFormatter(formatter)
    root.addHandler(file_handler)
    root.setLevel(level)
    for noisy in NOISY_LOGGERS:
        logging.getLogger(noisy).setLevel(logging.WARNING)


#: Wartości parametrów zapytania, które są poświadczeniami (kod autoryzacji, tokeny OIDC).
_TOKEN_IN_ADDRESS = re.compile(
    r"([?&](?:code|id_token_hint|refresh_token|access_token|token)=)[^&\s]*"
)


class TokenFilterInAddresses(logging.Filter):
    """Maskuje poświadczenia w adresach dziennika dostępu serwera (``uvicorn.access``)."""

    def filter(self, record: logging.LogRecord) -> bool:
        if isinstance(record.args, tuple):
            record.args = tuple(
                _TOKEN_IN_ADDRESS.sub(r"\1***", value) if isinstance(value, str) else value
                for value in record.args
            )
        return True


def mask_tokens_in_access_log() -> None:
    """Dodaje ``FiltrTokenowWAdresach`` do dziennika dostępu uvicorn (raz na proces)."""
    log = logging.getLogger("uvicorn.access")
    if not any(isinstance(filter_, TokenFilterInAddresses) for filter_ in log.filters):
        log.addFilter(TokenFilterInAddresses())

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
