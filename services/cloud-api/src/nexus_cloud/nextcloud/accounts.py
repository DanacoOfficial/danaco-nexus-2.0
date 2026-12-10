# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/cloud-api/src/nexus_cloud/nextcloud/accounts.py
# Responsibility:   Implements accounts.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-10
# License:          see the LICENSE file or https://www.danaco-group.pl

"""Konta Nextcloud użytkowników Nexusa: uid = ``sub``, hasło w tabeli ``app.cloud_accounts``.

Hasło leży w bazie zaszyfrowane AES-256-GCM kluczem z ustawień: kolumna ``password_enc`` zawiera
12 bajtów nonce i szyfrogram, a dane dodatkowe to ``sub``, więc szyfrogramu nie da się przenieść
na inne konto.

Konto powstaje przy pierwszym użyciu Cloud przez API provisioning Nextclouda (OCS, konto
administracyjne z ustawień). Kilka procesów usługi zakłada konto raz: blokada doradcza
``pg_advisory_xact_lock`` na kluczu konta trwa do końca transakcji zapisu. Konto, które istnieje
w Nextcloudzie bez wpisu w bazie (przerwany wcześniejszy zapis), dostaje nowe hasło.
"""

import asyncio
import secrets
from dataclasses import dataclass
from typing import Any, Final

import httpx
from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from nexus_api_contracts.problems import ProblemError
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

#: Nextcloud zwraca ten kod OCS po udanej operacji.
OCS_OK: Final = 100

#: Nextcloud zwraca ten kod OCS, gdy konto o podanym uid już istnieje.
OCS_USER_EXISTS: Final = 102

#: Hasło konta Nextcloud ma tyle bajtów losowych przed kodowaniem base64url.
PASSWORD_BYTES: Final = 32

OCS_TIMEOUT_SECONDS: Final = 15.0

#: Nonce AES-GCM ma tyle bajtów.
NONCE_BYTES: Final = 12

_SELECT: Final = text("SELECT password_enc FROM app.cloud_accounts WHERE sub = :sub")
_LOCK: Final = text("SELECT pg_advisory_xact_lock(hashtextextended(:key, 0))")
_INSERT: Final = text(
    "INSERT INTO app.cloud_accounts (sub, password_enc) VALUES (:sub, :password_enc)"
)


@dataclass(frozen=True)
class Credentials:
    """Klasa przechowuje dane logowania WebDAV konta Nextcloud."""

    user: str
    password: str


@dataclass(frozen=True)
class AdminAccount:
    """Klasa przechowuje konto administracyjne Nextclouda do API provisioning."""

    user: str
    password: str


def _unavailable() -> ProblemError:
    return ProblemError(
        "service-unavailable",
        "Nie udało się przygotować dysku konta. Spróbuj ponownie za chwilę.",
        dependency="nextcloud",
        retry_after_seconds=30,
    )


class AccountStore:
    """Klasa wydaje dane logowania konta Nextcloud dla ``sub``, zakładając konto przy pierwszym
    użyciu."""

    def __init__(
        self,
        sessions: async_sessionmaker[AsyncSession],
        http: httpx.AsyncClient,
        base_url: str,
        admin: AdminAccount,
        key: bytes,
    ) -> None:
        self._cipher = AESGCM(key)
        self._sessions = sessions
        self._http = http
        self._base_url = base_url.rstrip("/")
        self._admin = httpx.BasicAuth(admin.user, admin.password)
        self._known: dict[str, Credentials] = {}
        self._guard = asyncio.Lock()

    async def credentials(self, sub: str) -> Credentials:
        """Metoda zwraca dane logowania konta ``sub``; brak konta oznacza jego założenie."""
        known = self._known.get(sub)
        if known is not None:
            return known
        async with self._guard:
            created = await self._load_or_create(sub)
        self._known[sub] = created
        return created

    async def _load_or_create(self, sub: str) -> Credentials:
        async with self._sessions() as session, session.begin():
            row = (await session.execute(_SELECT, {"sub": sub})).first()
            if row is not None:
                return Credentials(sub, self._decrypt(sub, row.password_enc))
            await session.execute(_LOCK, {"key": f"cloud-account:{sub}"})
            row = (await session.execute(_SELECT, {"sub": sub})).first()
            if row is not None:
                return Credentials(sub, self._decrypt(sub, row.password_enc))
            password = secrets.token_urlsafe(PASSWORD_BYTES)
            await self._provision(sub, password)
            await session.execute(
                _INSERT, {"sub": sub, "password_enc": self._encrypt(sub, password)}
            )
            return Credentials(sub, password)

    def seal(self, context: str, secret: str) -> bytes:
        """Metoda szyfruje sekret kluczem kont; ``context`` wiąże szyfrogram z jednym wierszem."""
        return self._encrypt(context, secret)

    def unseal(self, context: str, stored: bytes) -> str:
        """Metoda odszyfrowuje sekret zapisany metodą ``seal`` z tym samym ``context``."""
        return self._decrypt(context, stored)

    def _encrypt(self, sub: str, password: str) -> bytes:
        nonce = secrets.token_bytes(NONCE_BYTES)
        return nonce + self._cipher.encrypt(nonce, password.encode(), sub.encode())

    def _decrypt(self, sub: str, stored: bytes) -> str:
        try:
            plain = self._cipher.decrypt(
                bytes(stored[:NONCE_BYTES]), bytes(stored[NONCE_BYTES:]), sub.encode()
            )
        except InvalidTag as error:
            # Zmieniony klucz albo uszkodzony wiersz uniemożliwia dostęp do dysku konta.
            raise _unavailable() from error
        return plain.decode()

    async def _ocs(self, method: str, path: str, data: dict[str, str]) -> int:
        try:
            response = await self._http.request(
                method,
                f"{self._base_url}/ocs/v1.php/cloud/{path}",
                data=data,
                auth=self._admin,
                headers={"OCS-APIRequest": "true", "Accept": "application/json"},
                timeout=OCS_TIMEOUT_SECONDS,
            )
            document: Any = response.json()
            return int(document["ocs"]["meta"]["statuscode"])
        except (httpx.HTTPError, ValueError, KeyError, TypeError) as error:
            raise _unavailable() from error

    async def _provision(self, sub: str, password: str) -> None:
        status = await self._ocs("POST", "users", {"userid": sub, "password": password})
        if status == OCS_USER_EXISTS:
            status = await self._ocs("PUT", f"users/{sub}", {"key": "password", "value": password})
        if status != OCS_OK:
            raise _unavailable()


# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
