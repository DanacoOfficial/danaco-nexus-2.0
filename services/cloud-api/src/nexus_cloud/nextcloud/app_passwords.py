# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/cloud-api/src/nexus_cloud/nextcloud/app_passwords.py
# Responsibility:   Issues and revokes Nextcloud app passwords of device WebDAV access.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-10
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Hasła aplikacji Nextclouda dla dostępu WebDAV urządzeń (API OCS ``core``).

Wydanie (``GET /ocs/v2.php/core/getapppassword``) działa hasłem usługi konta. Nextcloud nadaje
hasłu nazwę z nagłówka ``User-Agent``, więc klient przekazuje w nim nazwę poświadczenia.
Cofnięcie (``DELETE /ocs/v2.php/core/apppassword``) działa samym hasłem aplikacji, które
Nextcloud usuwa razem z tokenem sesji urządzenia.
"""

from typing import Final

import httpx
from nexus_api_contracts.problems import ProblemError

TIMEOUT_SECONDS: Final = 15.0
ISSUE_PATH: Final = "/ocs/v2.php/core/getapppassword"
REVOKE_PATH: Final = "/ocs/v2.php/core/apppassword"
OCS_HEADERS: Final = {"OCS-APIRequest": "true", "Accept": "application/json"}


def _unavailable() -> ProblemError:
    return ProblemError(
        "service-unavailable",
        "Magazyn plików jest chwilowo niedostępny. Spróbuj ponownie za chwilę.",
        dependency="nextcloud",
        retry_after_seconds=30,
    )


class AppPasswords:
    """Klasa wydaje i cofa hasła aplikacji Nextclouda jednego konta."""

    def __init__(self, http: httpx.AsyncClient, base_url: str, user: str) -> None:
        self._http = http
        self._base = base_url.rstrip("/")
        self._user = user

    async def issue(self, password: str, token_name: str) -> str:
        """Metoda wydaje nowe hasło aplikacji o nazwie ``token_name``."""
        try:
            response = await self._http.get(
                self._base + ISSUE_PATH,
                params={"format": "json"},
                auth=httpx.BasicAuth(self._user, password),
                headers={**OCS_HEADERS, "User-Agent": token_name},
                timeout=TIMEOUT_SECONDS,
            )
            response.raise_for_status()
            return str(response.json()["ocs"]["data"]["apppassword"])
        except (httpx.HTTPError, ValueError, KeyError, TypeError) as error:
            raise _unavailable() from error

    async def revoke(self, app_password: str) -> None:
        """Metoda cofa hasło aplikacji; hasło już nieważne nie jest błędem."""
        try:
            response = await self._http.delete(
                self._base + REVOKE_PATH,
                params={"format": "json"},
                auth=httpx.BasicAuth(self._user, app_password),
                headers=OCS_HEADERS,
                timeout=TIMEOUT_SECONDS,
            )
        except httpx.HTTPError as error:
            raise _unavailable() from error
        if response.status_code == 401:
            return
        if response.status_code >= 300:
            raise _unavailable()


# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
