# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/cloud-api/src/nexus_cloud/nextcloud/shares.py
# Responsibility:   Manages public link shares through the Nextcloud OCS sharing API.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-10
# License:          see the LICENSE file or https://www.danaco-group.pl

"""Linki publiczne konta przez API OCS ``files_sharing`` Nextclouda (wersja 2, JSON).

Klient działa danymi logowania konta, więc widzi i zmienia wyłącznie udziały tego konta.
Domyślną i najdłuższą datę wygaśnięcia linku oraz ochronę przed odgadywaniem ustawia
konfiguracja Nextclouda (``shareapi_default_expire_date``, ``bruteforcesettings``).
"""

from dataclasses import dataclass
from datetime import date
from typing import Any, Final

import httpx
from nexus_api_contracts.problems import ProblemError

#: Nextcloud oznacza link publiczny tym typem udziału.
LINK_SHARE: Final = 3

#: Maska uprawnień Nextclouda sumuje odczyt (1), zmianę (2), tworzenie (4) i usuwanie (8).
READ: Final = 1
EDIT_FILE: Final = 3
EDIT_FOLDER: Final = 15

TIMEOUT_SECONDS: Final = 15.0

SHARES_PATH: Final = "/ocs/v2.php/apps/files_sharing/api/v1/shares"


@dataclass(frozen=True)
class LinkShare:
    """Klasa opisuje link publiczny pliku albo folderu."""

    share_id: str
    path: str
    file_id: int
    permission: str
    url: str
    expires_on: date | None
    has_password: bool
    label: str


def permissions_for(permission: str, is_folder: bool) -> int:
    """Funkcja zamienia uprawnienie API (``read``, ``edit``) na maskę Nextclouda."""
    if permission == "read":
        return READ
    return EDIT_FOLDER if is_folder else EDIT_FILE


def _expiration(raw: Any) -> date | None:
    if not raw:
        return None
    return date.fromisoformat(str(raw)[:10])


def _share(data: dict[str, Any]) -> LinkShare:
    permissions = int(data.get("permissions") or READ)
    return LinkShare(
        share_id=str(data["id"]),
        path=str(data.get("path") or "/"),
        file_id=int(data.get("file_source") or data.get("item_source") or 0),
        permission="edit" if permissions & 2 else "read",
        url=str(data.get("url") or ""),
        expires_on=_expiration(data.get("expiration")),
        # Nextcloud zwraca skrót hasła linku w polu password albo share_with.
        has_password=bool(data.get("password") or data.get("share_with")),
        label=str(data.get("label") or ""),
    )


def _problem(status: int, message: str) -> ProblemError:
    if status == 404:
        return ProblemError("not-found", "Nie ma takiego udziału ani pliku.")
    if status == 400:
        return ProblemError(
            "validation-failed",
            "Nextcloud odrzucił parametry udziału.",
            errors=[{"pointer": "", "detail": message[:300]}],
        )
    if status == 403:
        return ProblemError(
            "validation-failed",
            "Nextcloud nie pozwala udostępnić tego elementu.",
            errors=[{"pointer": "/path", "detail": "element nie może być udostępniony"}],
        )
    return ProblemError(
        "service-unavailable",
        "Magazyn plików jest chwilowo niedostępny. Spróbuj ponownie za chwilę.",
        dependency="nextcloud",
        retry_after_seconds=30,
    )


class ShareClient:
    """Klasa zarządza linkami publicznymi jednego konta Nextcloud."""

    def __init__(self, http: httpx.AsyncClient, base_url: str, user: str, password: str) -> None:
        self._http = http
        self._auth = httpx.BasicAuth(user, password)
        self._url = f"{base_url.rstrip('/')}{SHARES_PATH}"

    async def _call(
        self,
        method: str,
        suffix: str = "",
        *,
        params: dict[str, str] | None = None,
        data: dict[str, str] | None = None,
    ) -> Any:
        try:
            response = await self._http.request(
                method,
                self._url + suffix,
                params={"format": "json", **(params or {})},
                data=data,
                auth=self._auth,
                headers={"OCS-APIRequest": "true", "Accept": "application/json"},
                timeout=TIMEOUT_SECONDS,
            )
            document = response.json()
            meta = document["ocs"]["meta"]
        except (httpx.HTTPError, ValueError, KeyError, TypeError) as error:
            raise _problem(503, "") from error
        status = int(meta.get("statuscode") or response.status_code)
        if status >= 300:
            raise _problem(status, str(meta.get("message") or ""))
        return document["ocs"]["data"]

    async def for_path(self, path: str) -> list[LinkShare]:
        """Metoda zwraca linki publiczne elementu ``path``."""
        data = await self._call("GET", params={"path": path, "reshares": "true"})
        return [
            _share(item) for item in data or [] if int(item.get("share_type", -1)) == LINK_SHARE
        ]

    async def get(self, share_id: str) -> LinkShare:
        """Metoda zwraca link publiczny o identyfikatorze ``share_id``."""
        data = await self._call("GET", f"/{share_id}")
        items = data if isinstance(data, list) else [data]
        links = [item for item in items if int(item.get("share_type", -1)) == LINK_SHARE]
        if not links:
            raise _problem(404, "")
        return _share(links[0])

    async def create(
        self,
        path: str,
        permissions: int,
        *,
        password: str | None,
        expires_on: date | None,
        label: str | None,
    ) -> LinkShare:
        """Metoda tworzy link publiczny elementu ``path``."""
        form = {"path": path, "shareType": str(LINK_SHARE), "permissions": str(permissions)}
        if password:
            form["password"] = password
        if expires_on is not None:
            form["expireDate"] = expires_on.isoformat()
        if label:
            form["label"] = label
        return _share(await self._call("POST", data=form))

    async def update(self, share_id: str, changes: dict[str, str]) -> LinkShare:
        """Metoda zmienia pola linku; Nextcloud przyjmuje jedno pole na żądanie."""
        current: LinkShare | None = None
        for key, value in changes.items():
            current = _share(await self._call("PUT", f"/{share_id}", data={key: value}))
        return current or await self.get(share_id)

    async def delete(self, share_id: str) -> None:
        """Metoda usuwa link publiczny."""
        await self._call("DELETE", f"/{share_id}")


# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
