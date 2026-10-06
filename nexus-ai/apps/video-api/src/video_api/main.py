"""Punkt wejścia procesu `video-api`."""

import uvicorn
from nexus_video_api import Settings, create_app
from nexus_video_api.settings import HOST


def run() -> None:
    settings = Settings.from_environment()
    uvicorn.run(create_app(), host=HOST, port=settings.http_port)
