# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
"""Punkt wejścia procesu `audio-api`."""

import uvicorn
from nexus_audio_api import Settings, create_app
from nexus_audio_api.settings import HOST


def run() -> None:
    settings = Settings.from_environment()
    uvicorn.run(create_app(settings), host=HOST, port=settings.http_port)
