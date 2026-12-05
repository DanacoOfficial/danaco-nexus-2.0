# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/cloud-api/src/nexus_cloud/readiness/storage_probe.py
# Responsibility:   Implements storage_probe.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Kontrola `rodzaj=ciezka`: zapis, odczyt i usunięcie pliku próbnego w koncie technicznym."""

import uuid

import httpx

from nexus_cloud.readiness.report import Check
from nexus_cloud.runtime import Runtime

NAME = "storage_probe"
PROBE_CONTENT = b"nexus-cloud-readiness-probe"
NOT_CONFIGURED = "not_configured"
FAILED = "failed"


async def check_storage_probe(runtime: Runtime) -> Check:
    account = runtime.settings.probe_account
    if account is None:
        return Check(NAME, False, details=NOT_CONFIGURED)
    base = f"{runtime.settings.nextcloud_url}/remote.php/dav/files/{account.user}"
    url = f"{base}/readiness-probe-{uuid.uuid4()}.txt"
    auth = httpx.BasicAuth(account.user, account.password)
    written = await runtime.http.put(url, content=PROBE_CONTENT, auth=auth)
    if written.status_code not in (201, 204):
        return Check(NAME, False, details=FAILED)
    try:
        read = await runtime.http.get(url, auth=auth)
        intact = read.status_code == 200 and read.content == PROBE_CONTENT
    finally:
        await runtime.http.delete(url, auth=auth)
    return Check(NAME, intact, details="" if intact else FAILED)

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
