"""Punkt wejścia procesu `studio-api`."""

import uvicorn
from nexus_studio_api import Settings, create_app
from nexus_studio_api.settings import HOST


def run() -> None:
    settings = Settings.from_environment()
    uvicorn.run(create_app(), host=HOST, port=settings.http_port)
