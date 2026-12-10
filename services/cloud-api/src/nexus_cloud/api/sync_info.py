# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/cloud-api/src/nexus_cloud/api/sync_info.py
# Responsibility:   Implements the desktop and mobile synchronisation information route.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-10
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Dane konfiguracji aplikacji Nextcloud (``GET /api/cloud/v1/sync-info``).

Odpowiedź podaje adres serwera, adres WebDAV i login konta, treść kodu QR logowania aplikacji
Nextcloud (``nc://login/server:<adres>``, bez hasła) i odnośniki do aplikacji. Logowanie w
aplikacji przechodzi przez Login Flow v2 i ``user_oidc``. Uprawnienie planu ``cloud.desktop_sync``
zależy od trasy uprawnień ``nexus-billing`` i nie jest jeszcze sprawdzane.
"""

from typing import Final

from fastapi import APIRouter, Request
from pydantic import BaseModel

from nexus_cloud.api.files import Reader
from nexus_cloud.runtime import Runtime

router = APIRouter()

APP_LINKS: Final = {
    "desktop": "https://nextcloud.com/install/#install-clients",
    "android": "https://play.google.com/store/apps/details?id=com.nextcloud.client",
    "ios": "https://apps.apple.com/app/nextcloud/id1125420102",
}


class SyncInfo(BaseModel):
    """Model opisuje dane potrzebne do skonfigurowania aplikacji Nextcloud."""

    server_url: str
    webdav_url: str
    uid: str
    qr_payload: str
    apps: dict[str, str]


@router.get("/sync-info")
async def sync_info(request: Request, caller: Reader) -> SyncInfo:
    runtime: Runtime = request.app.state.runtime
    account = await runtime.accounts.credentials(caller.sub)
    server = runtime.settings.nextcloud_public_url
    return SyncInfo(
        server_url=server,
        webdav_url=f"{server}/remote.php/dav/files/{account.user}/",
        uid=account.user,
        qr_payload=f"nc://login/server:{server}",
        apps=dict(APP_LINKS),
    )


# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
