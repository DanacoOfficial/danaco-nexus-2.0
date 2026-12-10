# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           tools/cloud-generate-openapi.py
# Responsibility:   Implements cloud-generate-openapi.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Zapisuje `contracts/schemas/cloud/openapi.json` wygenerowany z kodu usługi (bez połączeń z zależnościami)."""

from pathlib import Path

from nexus_cloud.openapi import build_document, render
from nexus_cloud.runtime import Runtime
from nexus_cloud.settings import NextcloudAdmin, Settings
from nexus_events.config import EventBusSettings

TARGET = Path(__file__).resolve().parents[1] / "contracts" / "schemas" / "cloud" / "openapi.json"


def offline_settings() -> Settings:
    """Zasoby są tworzone leniwie, więc adresy zastępcze wystarczą do zbudowania aplikacji."""
    return Settings(
        environment="test",
        version="0.0.0",
        api_port=9290,
        internal_port=9291,
        database_url="postgresql+psycopg://offline@/offline",
        issuer="https://identity.invalid",
        jwks_url="https://identity.invalid/.well-known/jwks.json",
        nextcloud_url="http://127.0.0.1:9292",
        nextcloud_public_url="https://cloud.invalid",
        clamd_socket="/nonexistent/clamd.sock",
        event_bus=EventBusSettings(environment="test", valkey_socket="/nonexistent/valkey.sock"),
        nextcloud_admin=NextcloudAdmin(user="offline", password="offline"),
        account_key=bytes(32),
    )


def main() -> None:
    TARGET.write_text(render(build_document(Runtime.open(offline_settings()))), encoding="utf-8")


if __name__ == "__main__":
    main()

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
