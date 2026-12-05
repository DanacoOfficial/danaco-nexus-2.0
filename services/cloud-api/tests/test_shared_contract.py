# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/cloud-api/tests/test_shared_contract.py
# Responsibility:   Implements test_shared_contract.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Test kontraktowy wspólny uruchomiony na prawdziwej aplikacji usługi.

Zgodnie z rozdziałem „Test kontraktowy wspólny” konwencji API w overview.md.
"""

from collections.abc import Iterator, Mapping
from typing import Any

import pytest
from fastapi.testclient import TestClient
from nexus_api_contracts import contract_suite as suite
from nexus_api_contracts.internal_routes import routes_without_clients

from conftest import close_runtime
from nexus_cloud.app import INTERNAL_PREFIX, create_api_app, create_internal_app
from nexus_cloud.runtime import Runtime
from support import extra_routes
from support.tokens import bearer

PREFIX = "/api/cloud/v1"


@pytest.fixture
def clients(runtime: Runtime) -> Iterator[tuple[TestClient, TestClient]]:
    api = create_api_app(runtime, [extra_routes.user_routes()])
    internal = create_internal_app(runtime, [extra_routes.internal_routes()])
    with (
        TestClient(api, raise_server_exceptions=False) as api_client,
        TestClient(internal, raise_server_exceptions=False) as internal_client,
    ):
        yield api_client, internal_client
        close_runtime(api_client, runtime)


def build_target(api: TestClient, openapi: Mapping[str, Any]) -> suite.ContractTarget:
    def send(case: suite.ContractCase) -> suite.ContractResponse:
        response = api.request(case.method, case.path, headers=dict(case.headers), json=case.json)
        body = response.json() if response.content else None
        return suite.ContractResponse(
            response.status_code, dict(response.headers), body, response.text
        )

    return suite.ContractTarget(
        send=send,
        openapi=openapi,
        unauthenticated=suite.ContractCase("GET", f"{PREFIX}/test-items/item-1"),
        forbidden=suite.ContractCase(
            "GET", f"{PREFIX}/test-items/item-1", bearer(scope="nexus.other")
        ),
        missing=suite.ContractCase("GET", f"{PREFIX}/nie-ma-takiej-trasy", bearer()),
        invalid=suite.ContractCase("POST", f"{PREFIX}/test-items", bearer(), {"name": ""}),
        server_error=suite.ContractCase("GET", f"{PREFIX}/test-failure", bearer()),
        other_account_resource=suite.ContractCase(
            "GET",
            f"{PREFIX}/test-items/item-1",
            bearer(sub="8a1b2c3d-0000-4000-8000-000000000001"),
        ),
        exception_marker=extra_routes.EXCEPTION_MARKER,
    )


def test_service_satisfies_shared_contract(
    clients: tuple[TestClient, TestClient], runtime: Runtime
) -> None:
    api, _ = clients
    openapi = create_internal_app(runtime, [extra_routes.internal_routes()]).openapi()
    suite.assert_contract(build_target(api, openapi))


def test_internal_route_without_client_list_fails_contract(runtime: Runtime) -> None:
    openapi = create_internal_app(runtime, [extra_routes.internal_routes(listed=False)]).openapi()
    assert routes_without_clients(openapi) == [f"GET {INTERNAL_PREFIX}/test-ping"]

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
