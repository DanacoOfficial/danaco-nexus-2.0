# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/chat-api/tests/test_worker.py
# Responsibility:   Implements test_worker.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-10
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Proces roboczy czatu: relay zdarzeń `event_outbox` do strumienia `nexus:events:chat`."""

import asyncio
import json
import os
import signal
import subprocess
import sys
import time
import uuid
from pathlib import Path
from typing import Any, cast

import httpx
import valkey
from nexus_events import OutboxRelay
from nexus_events.streams import stream_name

from nexus_chat.runtime import Runtime
from support.chat_api import FIRST_USER, SECOND_USER, direct, headers_for
from support.process import minimal_process_environment
from support.valkey_instance import ValkeyInstance

SOURCE_DIRECTORY = Path(__file__).resolve().parents[1] / "src"
WORKER_START = "from nexus_chat.worker import main; main()"
EXIT_TIMEOUT_SECONDS = 15


def stream_types(socket: str) -> list[str]:
    with valkey.Valkey(unix_socket_path=socket, decode_responses=True) as client:
        entries = cast(list[Any], client.xrange(stream_name("test", "chat")))
    return [json.loads(fields["envelope"])["type"] for _, fields in entries]


async def _send(api: httpx.AsyncClient) -> None:
    conversation = await direct(api, FIRST_USER, SECOND_USER)
    response = await api.post(
        f"/api/chat/v1/conversations/{conversation['id']}/messages",
        headers=headers_for(FIRST_USER),
        json={"client_msg_id": str(uuid.uuid4()), "body": "Cześć"},
    )
    assert response.status_code == 201


async def test_relay_publishes_chat_events(
    api: httpx.AsyncClient, runtime: Runtime, valkey_server: ValkeyInstance
) -> None:
    await _send(api)
    relay = OutboxRelay(runtime.settings.database_url, runtime.settings.event_bus)
    try:
        published = await relay.publish_pending()
    finally:
        await relay.close()
    assert published >= 3
    types = stream_types(valkey_server.socket)
    assert "chat.message.created" in types
    assert "chat.request.created" in types


def _wait_until(condition: Any, timeout: float = 20.0) -> None:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if condition():
            return
        time.sleep(0.1)
    raise AssertionError("warunek niespełniony w czasie")


async def test_worker_process_relays_and_stops_on_sigterm(
    api: httpx.AsyncClient, environment: dict[str, str], valkey_server: ValkeyInstance
) -> None:
    process_environment = {
        **os.environ,
        **environment,
        "PYTHONPATH": str(SOURCE_DIRECTORY),
    }
    before = stream_types(valkey_server.socket).count("chat.message.created")
    worker = await asyncio.create_subprocess_exec(
        sys.executable, "-c", WORKER_START, env=process_environment
    )
    try:
        await _send(api)
        await asyncio.to_thread(
            _wait_until,
            lambda: stream_types(valkey_server.socket).count("chat.message.created") > before,
        )
        worker.send_signal(signal.SIGTERM)
        assert await asyncio.wait_for(worker.wait(), EXIT_TIMEOUT_SECONDS) == 0
    finally:
        if worker.returncode is None:
            worker.kill()
            await worker.wait()


def test_worker_exits_with_message_on_invalid_configuration() -> None:
    result = subprocess.run(
        [sys.executable, "-c", WORKER_START],
        env={**minimal_process_environment(), "PYTHONPATH": str(SOURCE_DIRECTORY)},
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode != 0
    assert "DANACO_NEXUS_2_ENVIRONMENT" in result.stderr


# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
