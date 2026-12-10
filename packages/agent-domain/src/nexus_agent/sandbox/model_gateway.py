# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/agent-domain/src/nexus_agent/sandbox/model_gateway.py
# Responsibility:   Implements model_gateway.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-10
# License:          see the LICENSE file or https://www.danaco-group.pl

"""Relay bramy modeli: proces CLI w sandboxie korzysta z bramy modeli Danaco bez klucza bramy.

Agent łączy się z modelami przez bramę modeli Danaco. Adres bramy podaje ustawienie
``DANACO_NEXUS_2_MODEL_GATEWAY_URL``, a klucz bramy leży w pliku
``DANACO_NEXUS_2_MODEL_GATEWAY_KEY_FILE``; kod nie zawiera adresu żadnego hosta.

Zmienne procesu w sandboxie są czytelne dla poleceń Bash agenta (``/proc/<pid>/environ``
i ``/proc/1/cmdline`` procesu ``bwrap``), więc klucz bramy nie wchodzi do sandboxa. Proces CLI
dostaje adres relay na pętli zwrotnej i token jednego przebiegu. Relay działa poza sandboxem,
sprawdza token przebiegu, zastępuje go kluczem bramy, dopisuje identyfikator konta Nexusa
(``x-nexus-account``) i przesyła żądanie do bramy. Odpowiedź, także strumień SSE, wraca bez
zmian. Token przebiegu otwiera wyłącznie relay tego przebiegu, a brama rozlicza zużycie na konto.
"""

from __future__ import annotations

import asyncio
import hmac
import logging
import secrets
import ssl
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import urlsplit

from nexus_agent.sandbox.socket_server import (
    LOOPBACK,
    MAX_HEADERS,
    ThreadedServer,
    pump,
    read_headers,
    respond,
)

logger = logging.getLogger(__name__)

#: Relay bramy słucha w sandboxie bez sieci hosta na tym porcie pętli zwrotnej.
GATEWAY_PORT = 3129

#: Nagłówek niesie identyfikator konta Nexusa, na które brama rozlicza zużycie.
ACCOUNT_HEADER = "x-nexus-account"

#: Relay łączy się z bramą najwyżej przez tyle sekund.
CONNECTION_TIME_S = 20

#: Relay nie przesyła tych nagłówków: uwierzytelnienie, adres i sterowanie połączeniem ustala sam.
DROPPED_HEADERS = frozenset(
    {
        "authorization",
        "x-api-key",
        "host",
        "connection",
        "keep-alive",
        "proxy-authorization",
        "proxy-connection",
        ACCOUNT_HEADER,
    }
)


class GatewayError(Exception):
    """Wyjątek oznacza błędną konfigurację bramy albo błędne żądanie procesu CLI."""


class Unauthorized(GatewayError):
    """Wyjątek oznacza żądanie bez ważnego tokenu przebiegu."""


@dataclass(frozen=True)
class GatewayTarget:
    """Klasa opisuje adres bramy modeli rozłożony na części."""

    scheme: str
    host: str
    port: int
    base_path: str

    @classmethod
    def parse(cls, url: str) -> GatewayTarget:
        """Metoda rozkłada adres bramy; dopuszcza wyłącznie schematy ``https`` i ``http``."""
        parts = urlsplit(url.strip())
        if parts.scheme not in {"https", "http"} or not parts.hostname:
            raise GatewayError(
                f"adres bramy modeli musi mieć postać https://host[:port][/ścieżka]: {url!r}"
            )
        if parts.query or parts.fragment or parts.username or parts.password:
            raise GatewayError(
                "adres bramy modeli nie może zawierać zapytania, kotwicy ani danych logowania"
            )
        default = 443 if parts.scheme == "https" else 80
        return cls(
            parts.scheme, parts.hostname, parts.port or default, parts.path.rstrip("/")
        )

    @property
    def host_header(self) -> str:
        """Właściwość zwraca wartość nagłówka ``Host`` dla bramy."""
        host = f"[{self.host}]" if ":" in self.host else self.host
        default = 443 if self.scheme == "https" else 80
        return host if self.port == default else f"{host}:{self.port}"

    @property
    def url(self) -> str:
        """Właściwość zwraca adres bramy w postaci zapisanej w zmiennej ``ANTHROPIC_BASE_URL``."""
        return f"{self.scheme}://{self.host_header}{self.base_path}"


@dataclass(frozen=True)
class GatewayConfig:
    """Klasa przechowuje adres bramy, klucz bramy i konto Nexusa jednego procesu CLI."""

    target: GatewayTarget
    key: str
    account: str


def configured(url: str) -> bool:
    """Funkcja zwraca prawdę, gdy instalacja ma ustawiony adres bramy modeli."""
    return bool(url.strip())


def read_key(path: Path | None) -> str:
    """Funkcja czyta klucz bramy z pliku; brak pliku albo pusty plik jest błędem konfiguracji."""
    if path is None:
        raise GatewayError("brak ustawienia DANACO_NEXUS_2_MODEL_GATEWAY_KEY_FILE")
    try:
        key = path.read_text(encoding="utf-8").strip()
    except OSError as error:
        raise GatewayError(
            f"nie można odczytać klucza bramy modeli z {path}: {error}"
        ) from error
    if not key:
        raise GatewayError(f"plik klucza bramy modeli {path} jest pusty")
    return key


def gateway_config(url: str, key_file: Path | None, account: str) -> GatewayConfig:
    """Funkcja buduje konfigurację bramy z ustawień instalacji i konta Nexusa."""
    return GatewayConfig(GatewayTarget.parse(url), read_key(key_file), account)


def direct_variables(config: GatewayConfig) -> dict[str, str]:
    """Funkcja zwraca zmienne procesu CLI bez sandboxa i bez narzędzi, który łączy się z bramą
    wprost."""
    return {
        "ANTHROPIC_BASE_URL": config.target.url,
        "ANTHROPIC_AUTH_TOKEN": config.key,
        "ANTHROPIC_CUSTOM_HEADERS": f"{ACCOUNT_HEADER}: {config.account}",
    }


def _credential(name: str, value: str) -> str:
    """Funkcja zwraca token z nagłówka uwierzytelnienia procesu CLI."""
    value = value.strip()
    if name == "authorization":
        scheme, _, token = value.partition(" ")
        return token.strip() if scheme.lower() == "bearer" else ""
    return value


def rewrite_request(head: str, *, token: str, config: GatewayConfig) -> bytes:
    """Funkcja sprawdza token przebiegu i zwraca nagłówki żądania dla bramy.

    ``head`` zawiera wiersz żądania i nagłówki bez pustego wiersza końcowego. Relay zastępuje
    uwierzytelnienie kluczem bramy, ustawia ``Host`` bramy, dopisuje konto Nexusa i zamyka
    połączenie po odpowiedzi (``Connection: close``).
    """
    request_line, *lines = head.split("\r\n")
    method, _, rest = request_line.partition(" ")
    path, _, version = rest.partition(" ")
    if not method or not path.startswith("/") or not version.startswith("HTTP/1."):
        raise GatewayError(
            "relay bramy przyjmuje wyłącznie żądania HTTP/1.x ze ścieżką"
        )
    kept: list[str] = []
    credentials: list[str] = []
    for line in lines:
        if not line:
            continue
        if line[0] in " \t" or ":" not in line:
            raise GatewayError("nagłówek żądania ma niepoprawną postać")
        name, _, value = line.partition(":")
        lowered = name.strip().lower()
        if lowered in {"authorization", "x-api-key"}:
            credentials.append(_credential(lowered, value))
        if lowered not in DROPPED_HEADERS:
            kept.append(f"{name.strip()}: {value.strip()}")
    if not any(hmac.compare_digest(given, token) for given in credentials if given):
        raise Unauthorized("brak ważnego tokenu przebiegu")
    out = [
        f"{method} {config.target.base_path}{path} {version}",
        f"Host: {config.target.host_header}",
        *kept,
        f"Authorization: Bearer {config.key}",
        f"{ACCOUNT_HEADER}: {config.account}",
        "Connection: close",
    ]
    return ("\r\n".join(out) + "\r\n\r\n").encode("latin-1")


class ModelGateway(ThreadedServer):
    """Klasa jest relay bramy modeli dla jednego procesu CLI, działającym we własnym wątku."""

    name = "relay-bramy-modeli"

    def __init__(self, config: GatewayConfig, sock: Path | None = None) -> None:
        super().__init__(sock)
        self.config = config
        self.token = secrets.token_urlsafe(32)
        self.requests = 0
        self.refusals = 0
        self._tls = (
            ssl.create_default_context() if config.target.scheme == "https" else None
        )

    @property
    def address(self) -> str:
        """Właściwość zwraca adres relay widziany przez proces CLI."""
        port = GATEWAY_PORT if self.sock is not None else self.port
        return f"http://{LOOPBACK}:{port}"

    @property
    def variables(self) -> dict[str, str]:
        """Właściwość zwraca zmienne procesu CLI, które kierują go do relay."""
        return {"ANTHROPIC_BASE_URL": self.address, "ANTHROPIC_AUTH_TOKEN": self.token}

    def _after_stop(self) -> None:
        if self.refusals:
            logger.warning(
                "Relay bramy modeli: odrzucono %s z %s żądań",
                self.refusals,
                self.requests,
            )

    async def _handle(
        self, reader: asyncio.StreamReader, writer: asyncio.StreamWriter
    ) -> None:
        self.requests += 1
        headers = await read_headers(reader)
        if headers is None:
            writer.close()
            return
        if len(headers) > MAX_HEADERS:
            await respond(writer, 431, "Za długie nagłówki", "Odmowa")
            return
        try:
            request = rewrite_request(
                headers.decode("latin-1").removesuffix("\r\n\r\n"),
                token=self.token,
                config=self.config,
            )
        except Unauthorized as error:
            self.refusals += 1
            await respond(writer, 401, str(error), "Unauthorized")
            return
        except GatewayError as error:
            self.refusals += 1
            await respond(writer, 400, str(error), "Bad Request")
            return
        target = self.config.target
        try:
            upstream_reader, upstream_writer = await asyncio.wait_for(
                asyncio.open_connection(
                    target.host,
                    target.port,
                    ssl=self._tls,
                    server_hostname=target.host if self._tls else None,
                ),
                timeout=CONNECTION_TIME_S,
            )
        except (OSError, TimeoutError, ssl.SSLError) as error:
            logger.warning(
                "Relay bramy modeli: brak połączenia z bramą %s: %s", target.url, error
            )
            await respond(writer, 502, "brama modeli jest niedostępna", "Bad Gateway")
            return
        upstream_writer.write(request)
        await upstream_writer.drain()
        await asyncio.gather(
            pump(reader, upstream_writer), pump(upstream_reader, writer)
        )


# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
