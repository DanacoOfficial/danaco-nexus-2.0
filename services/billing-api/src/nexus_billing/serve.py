# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/billing-api/src/nexus_billing/serve.py
# Responsibility:   Implements serve.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Uruchomienie procesów usługi: `python -m nexus_billing.serve api|webhooks`.

Rola `api` obsługuje port HTTP (trasy klienta) i port wewnętrzny (trasy usług) w jednym procesie
ze wspólnym silnikiem bazy; rola `webhooks` obsługuje port webhooków. Nasłuch tylko na 127.0.0.1.
"""

from __future__ import annotations

import argparse
import asyncio
import os
import sys
from collections.abc import Mapping, Sequence

import uvicorn
from fastapi import FastAPI

from nexus_billing import app_internal, app_public, app_webhooks, db
from nexus_billing.auth.tokens import build_verifier
from nexus_billing.catalog.service import build_service
from nexus_billing.config import PREFIX, ConfigError, Settings
from nexus_billing.entitlements.catalog.sync import synchronize_catalog
from nexus_billing.stripe.client import HttpStripeClient
from nexus_billing.stripe.settings import StripeSettings

HOST = "127.0.0.1"
EXIT_CONFIG = 78
ROLES = {
    "api": (("HTTP_PORT", app_public), ("INTERNAL_PORT", app_internal)),
    "webhooks": (("WEBHOOKS_PORT", app_webhooks),),
}


def port_from(env: Mapping[str, str], name: str) -> int:
    value = env.get(PREFIX + name)
    if not value or not value.isdigit():
        raise ConfigError(f"Brak liczbowego ustawienia {PREFIX}{name}.")
    return int(value)


async def serve(role: str, env: Mapping[str, str] | None = None) -> None:
    source = os.environ if env is None else env
    settings = Settings.from_environment(source)
    stripe_settings = StripeSettings.from_environment(settings, source, webhooks=role == "webhooks")
    stripe = HttpStripeClient(stripe_settings) if role == "api" else None
    shared = {"catalog": build_service(settings, stripe), "stripe": stripe} if stripe else {}
    engine = db.create_engine(settings)
    if role == "api":
        await synchronize_catalog(engine)
    verifier = build_verifier(settings)
    servers = []
    for port_name, module in ROLES[role]:
        app: FastAPI = module.create_app(settings, engine=engine, verifier=verifier, **shared)
        config = uvicorn.Config(
            app, host=HOST, port=port_from(source, port_name), server_header=False, log_config=None
        )
        servers.append(uvicorn.Server(config))
    try:
        await asyncio.gather(*(server.serve() for server in servers))
    finally:
        if stripe:
            await stripe.close()
        await engine.dispose()


def main(argv: Sequence[str] | None = None) -> None:
    parser = argparse.ArgumentParser(prog="nexus_billing.serve", description=__doc__)
    parser.add_argument("role", choices=sorted(ROLES))
    try:
        asyncio.run(serve(parser.parse_args(argv).role))
    except ConfigError as error:
        print(f"Błąd konfiguracji: {error}", file=sys.stderr)
        sys.exit(EXIT_CONFIG)


if __name__ == "__main__":
    main()

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
