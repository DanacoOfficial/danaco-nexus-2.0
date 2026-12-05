# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/account-panel-api/src/home_api/server.py
# Responsibility:   Implements server.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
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

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
