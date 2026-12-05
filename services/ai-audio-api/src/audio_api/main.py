# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/ai-audio-api/src/audio_api/main.py
# Responsibility:   Implements main.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Punkt wejścia procesu `audio-api`."""

import uvicorn
from nexus_audio_api import Settings, create_app
from nexus_audio_api.settings import HOST


def run() -> None:
    settings = Settings.from_environment()
    uvicorn.run(create_app(settings), host=HOST, port=settings.http_port)

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
