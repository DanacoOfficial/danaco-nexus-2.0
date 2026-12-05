# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/ai-audio-api/src/nexus_audio_api/app.py
# Responsibility:   Implements app.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Fabryka aplikacji FastAPI modułu audio."""

import logging
import threading
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI

from .engines.in_process_engine import InProcessVoiceEngine
from .engines.voice_engine import VoiceEngine
from .health import router as health_router
from .settings import Settings

logger = logging.getLogger(__name__)


def create_app(settings: Settings | None = None, engine: VoiceEngine | None = None) -> FastAPI:
    settings = settings or Settings()
    engine = engine or InProcessVoiceEngine(settings)

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        if settings.warm_up:
            threading.Thread(target=_warm_up, args=(engine,), name="warm-up", daemon=True).start()
        yield

    app = FastAPI(
        title="Nexus Audio",
        docs_url=None,
        redoc_url=None,
        openapi_url=None,
        lifespan=lifespan,
    )
    app.state.voice_engine = engine
    app.include_router(health_router)
    return app


def _warm_up(engine: VoiceEngine) -> None:
    failures = engine.warm_up()
    for model, reason in failures.items():
        logger.error("Model %s nie został wczytany: %s", model, reason)

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
