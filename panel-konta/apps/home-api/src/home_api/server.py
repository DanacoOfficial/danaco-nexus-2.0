import asyncio

import uvicorn

from home_api.config import get_settings
from home_api.main import create_app
from home_api.metrics import create_metrics_app


async def serve() -> None:
    settings = get_settings()
    app = create_app(settings)
    public = uvicorn.Server(
        uvicorn.Config(app, host=settings.host, port=settings.http_port, access_log=False)
    )
    internal = uvicorn.Server(
        uvicorn.Config(
            create_metrics_app(app.state.metrics),
            host=settings.host,
            port=settings.internal_port,
            access_log=False,
        )
    )
    await asyncio.gather(public.serve(), internal.serve())


def run() -> None:
    asyncio.run(serve())
