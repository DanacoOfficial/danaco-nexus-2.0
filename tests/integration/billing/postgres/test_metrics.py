# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           tests/integration/billing/postgres/test_metrics.py
# Responsibility:   Implements test_metrics.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Trasa `/metrics` na porcie wewnętrznym."""

from pathlib import Path

import pytest
from nexus_billing.app_internal import create_app
from sqlalchemy.engine import URL
from sqlalchemy.ext.asyncio import AsyncEngine
from support import bearer, http_client, settings, verifier

pytestmark = pytest.mark.postgres


async def test_metrics_lists_checks_for_allowed_service(
    database_url: URL, migrations_directory: Path, engine: AsyncEngine
) -> None:
    app = create_app(
        settings(database_url, None, migrations_directory), engine=engine, verifier=verifier()
    )
    headers = bearer(scope="nexus.billing.internal", client_id="nexus-platform-service")
    async with http_client(app) as http:
        response = await http.get("/metrics", headers=headers)
    assert response.status_code == 200
    assert (
        'nexus_billing_info{component="billing",environment="test",version="1.2.3"} 1'
        in response.text
    )
    assert 'nexus_billing_check_ok{name="database"} 1' in response.text

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
