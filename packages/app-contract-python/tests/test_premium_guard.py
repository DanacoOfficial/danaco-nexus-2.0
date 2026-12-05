# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/app-contract-python/tests/test_premium_guard.py
# Responsibility:   Implements test_premium_guard.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
import json
import logging

import httpx
import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from nexus_app_contract.premium import (
    VIOLATIONS_METRIC,
    PremiumEgressViolation,
    activate_egress_guard,
    uninstall_httpx_guard,
)
from nexus_app_contract.schemas import contracts_dir

TARGETS_FILE = contracts_dir().parent / "fixtures" / "extensions" / "premium-targets.json"
ACTIONS_URL = "https://agent.danaco-nexus.pl/api/agent/v1/actions"
OWN_URL = "https://mail.danaco-nexus.pl/api/mail/v1/messages"


def respond(request: httpx.Request) -> httpx.Response:
    return httpx.Response(202, json={"url": str(request.url)})


def reference_app() -> FastAPI:
    app = FastAPI()

    @app.post("/api/ref/v1/summarize")
    def summarize():
        with httpx.Client(transport=httpx.MockTransport(respond)) as client:
            return client.post(ACTIONS_URL, json={}).json()

    @app.post("/api/ref/v1/summarize-async")
    async def summarize_async():
        async with httpx.AsyncClient(transport=httpx.MockTransport(respond)) as client:
            return (await client.post(ACTIONS_URL, json={})).json()

    @app.get("/api/ref/v1/own")
    def own():
        with httpx.Client(transport=httpx.MockTransport(respond)) as client:
            return client.get(OWN_URL).json()

    return app


@pytest.fixture(autouse=True)
def restore_httpx():
    yield
    uninstall_httpx_guard()


def test_fail_raises_and_counts_for_sync_route():
    guard = activate_egress_guard(TARGETS_FILE, {"DANACO_NEXUS_2_PREMIUM_EGRESS_GUARD": "fail"})
    client = TestClient(reference_app())
    with pytest.raises(PremiumEgressViolation, match="agent"):
        client.post("/api/ref/v1/summarize")
    assert guard.violations() == 1
    assert guard.violations("agent") == 1


def test_fail_raises_and_counts_for_async_route():
    guard = activate_egress_guard(TARGETS_FILE, {"DANACO_NEXUS_2_PREMIUM_EGRESS_GUARD": "fail"})
    client = TestClient(reference_app())
    with pytest.raises(PremiumEgressViolation):
        client.post("/api/ref/v1/summarize-async")
    assert guard.violations() == 1


def test_warn_logs_counts_and_lets_request_through(caplog):
    guard = activate_egress_guard(TARGETS_FILE, {"DANACO_NEXUS_2_PREMIUM_EGRESS_GUARD": "warn"})
    client = TestClient(reference_app())
    with caplog.at_level(logging.WARNING, logger="nexus_app_contract.premium"):
        response = client.post("/api/ref/v1/summarize")
    assert response.status_code == 200
    assert guard.violations() == 1
    assert "agent.danaco-nexus.pl/api/agent/v1/actions" in caplog.text


def test_own_requests_are_not_counted():
    guard = activate_egress_guard(TARGETS_FILE, {"DANACO_NEXUS_2_PREMIUM_EGRESS_GUARD": "fail"})
    assert TestClient(reference_app()).get("/api/ref/v1/own").status_code == 200
    assert guard.violations() == 0


def test_off_does_not_install_guard():
    assert activate_egress_guard(TARGETS_FILE, {"DANACO_NEXUS_2_PREMIUM_EGRESS_GUARD": "off"}) is None
    assert TestClient(reference_app()).post("/api/ref/v1/summarize").status_code == 200


def test_query_string_is_kept_out_of_log(caplog):
    activate_egress_guard(TARGETS_FILE, {"DANACO_NEXUS_2_PREMIUM_EGRESS_GUARD": "warn"})
    with (
        caplog.at_level(logging.WARNING, logger="nexus_app_contract.premium"),
        httpx.Client(transport=httpx.MockTransport(respond)) as client,
    ):
        client.get(ACTIONS_URL + "?token=tajne")
    assert "tajne" not in caplog.text


def test_metrics_text_lists_counter_per_target():
    guard = activate_egress_guard(TARGETS_FILE, {"DANACO_NEXUS_2_PREMIUM_EGRESS_GUARD": "warn"})
    with httpx.Client(transport=httpx.MockTransport(respond)) as client:
        client.get(ACTIONS_URL)
        client.get("https://ai.danaco-nexus.pl/api/ai/v1/x")
    text = guard.metrics_text()
    assert f"# TYPE {VIOLATIONS_METRIC} counter" in text
    assert f'{VIOLATIONS_METRIC}{{target="agent"}} 1' in text
    assert f'{VIOLATIONS_METRIC}{{target="ai"}} 1' in text


def test_reinstall_does_not_stack_guards():
    first = activate_egress_guard(TARGETS_FILE, {"DANACO_NEXUS_2_PREMIUM_EGRESS_GUARD": "warn"})
    second = activate_egress_guard(TARGETS_FILE, {"DANACO_NEXUS_2_PREMIUM_EGRESS_GUARD": "warn"})
    with httpx.Client(transport=httpx.MockTransport(respond)) as client:
        client.get(ACTIONS_URL)
    assert (first.violations(), second.violations()) == (0, 1)


def test_missing_targets_file_fails_fast(tmp_path):
    with pytest.raises(FileNotFoundError):
        activate_egress_guard(tmp_path / "brak.json", {"DANACO_NEXUS_2_PREMIUM_EGRESS_GUARD": "fail"})


def test_invalid_targets_file_fails_fast(tmp_path):
    path = tmp_path / "cele.json"
    path.write_text(json.dumps({"schema_version": 1}), encoding="utf-8")
    with pytest.raises(ValueError, match="niezgodny ze schematem"):
        activate_egress_guard(path, {"DANACO_NEXUS_2_PREMIUM_EGRESS_GUARD": "fail"})

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
