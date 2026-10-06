"""Punkt wejścia procesu `audio-api`."""

import uvicorn
from nexus_audio_api import Settings, create_app
from nexus_audio_api.settings import HOST


def run() -> None:
    settings = Settings.from_environment()
    uvicorn.run(create_app(settings), host=HOST, port=settings.http_port)
