# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/ai-studio-api/src/nexus_studio_api/settings.py
# Responsibility:   Implements settings.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Ustawienia procesu API czytane ze zmiennych środowiska."""

import os
from dataclasses import dataclass

DEFAULT_HTTP_PORT = 9420
HTTP_PORT_VARIABLE = "DANACO_NEXUS_2_STUDIO_HTTP_PORT"
HOST = "127.0.0.1"


@dataclass(frozen=True)
class Settings:
    """Port HTTP; trasy wewnętrzne i metryki działają na porcie o jeden wyższym."""

    http_port: int = DEFAULT_HTTP_PORT

    @property
    def internal_port(self) -> int:
        return self.http_port + 1

    @classmethod
    def from_environment(cls) -> "Settings":
        raw = os.environ.get(HTTP_PORT_VARIABLE)
        if raw is None:
            return cls()
        try:
            port = int(raw)
        except ValueError:
            message = f"{HTTP_PORT_VARIABLE} musi być liczbą całkowitą, jest: {raw!r}"
            raise ValueError(message) from None
        if not 1 <= port <= 65534:
            raise ValueError(f"{HTTP_PORT_VARIABLE} poza zakresem 1-65534: {port}")
        return cls(http_port=port)

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
