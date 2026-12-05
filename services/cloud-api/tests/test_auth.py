# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/cloud-api/tests/test_auth.py
# Responsibility:   Implements test_auth.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
from fastapi.testclient import TestClient

from conftest import serving
from nexus_cloud.app import INTERNAL_PREFIX, create_api_app, create_internal_app
from nexus_cloud.runtime import Runtime
from support import extra_routes
from support.tokens import bearer

ME = "/api/cloud/v1/me"
INTERNAL_PING = f"{INTERNAL_PREFIX}/test-ping"


def test_me_returns_account_from_token(api_client: TestClient) -> None:
    response = api_client.get(ME, headers=bearer(scope="nexus.cloud.read", sub=extra_routes.OWNER))
    assert response.status_code == 200
    assert response.json() == {"sub": extra_routes.OWNER}


def test_me_without_token_is_401_problem(api_client: TestClient) -> None:
    response = api_client.get(ME)
    assert response.status_code == 401
    assert response.json()["type"].endswith("/authentication-required")


def test_me_with_invalid_token_is_401(api_client: TestClient) -> None:
    response = api_client.get(ME, headers={"Authorization": "Bearer niepoprawny"})
    assert response.status_code == 401


def test_me_with_wrong_audience_is_401(api_client: TestClient) -> None:
    assert api_client.get(ME, headers=bearer(aud="nexus-mail")).status_code == 401


def test_me_without_read_scope_is_403(api_client: TestClient) -> None:
    response = api_client.get(ME, headers=bearer(scope="nexus.cloud.internal"))
    assert response.status_code == 403
    assert response.json()["required_scope"] == "nexus.cloud.read"


def test_app_scope_expands_to_read(api_client: TestClient) -> None:
    assert api_client.get(ME, headers=bearer(scope="nexus.cloud")).status_code == 200


def test_internal_route_requires_listed_client_and_internal_scope(runtime: Runtime) -> None:
    app = create_internal_app(runtime, [extra_routes.internal_routes()])
    with serving(app, runtime) as client:
        allowed = client.get(
            INTERNAL_PING,
            headers=bearer(scope="nexus.cloud.internal", client_id=extra_routes.INTERNAL_CLIENT),
        )
        assert allowed.status_code == 200
        other_client = client.get(
            INTERNAL_PING, headers=bearer(scope="nexus.cloud.internal", client_id="nexus-chat-web")
        )
        assert other_client.status_code == 403
        assert other_client.json()["reason"] == "client_not_allowed"
        no_scope = client.get(
            INTERNAL_PING,
            headers=bearer(scope="nexus.cloud.read", client_id=extra_routes.INTERNAL_CLIENT),
        )
        assert no_scope.status_code == 403
        assert client.get(INTERNAL_PING).status_code == 401


def test_internal_routes_are_not_served_by_api_port(runtime: Runtime) -> None:
    app = create_api_app(runtime, [extra_routes.user_routes()])
    with serving(app, runtime) as client:
        response = client.get(INTERNAL_PING, headers=bearer(scope="nexus.cloud.internal"))
        assert response.status_code == 404

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
