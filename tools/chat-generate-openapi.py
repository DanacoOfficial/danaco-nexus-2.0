# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           tools/chat-generate-openapi.py
# Responsibility:   Implements chat-generate-openapi.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Zapisuje `contracts/schemas/chat/openapi.json` wygenerowany z kodu usługi (bez połączeń z zależnościami)."""

from pathlib import Path

from nexus_chat.config import Settings
from nexus_chat.openapi import build_document, render
from nexus_chat.runtime import Runtime
from nexus_events.config import EventBusSettings

TARGET = Path(__file__).resolve().parents[1] / "contracts" / "schemas" / "chat" / "openapi.json"


def offline_settings() -> Settings:
    """Silnik bazy łączy się leniwie, więc adres zastępczy wystarczy do zbudowania aplikacji."""
    return Settings(
        environment="test",
        version="0.0.0",
        api_port=9350,
        internal_port=9351,
        database_url="postgresql+psycopg://offline@/offline",
        issuer="https://identity.offline.invalid",
        jwks_url="https://identity.offline.invalid/.well-known/jwks.json",
        event_bus=EventBusSettings(environment="test", valkey_socket="/nonexistent/valkey.sock"),
    )


def main() -> None:
    TARGET.write_text(render(build_document(Runtime.open(offline_settings()))), encoding="utf-8")


if __name__ == "__main__":
    main()

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
