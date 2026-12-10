# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           tests/integration/agent/test_model_gateway.py
# Responsibility:   Implements test_model_gateway.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-10
# License:          see the LICENSE file or https://www.danaco-group.pl

"""Relay bramy modeli (D2): adres z ustawień, klucz poza sandboxem, token przebiegu i konto."""

from __future__ import annotations

import http.server
import subprocess
import threading
import urllib.error
import urllib.request
import uuid
from collections.abc import Iterator
from pathlib import Path
from typing import Any, ClassVar

import pytest
from nexus_agent.config import Settings
from nexus_agent.engine.cli_environment import cli_environment
from nexus_agent.sandbox import (
    bwrap,
    bwrap_runtime,
    model_gateway,
    network_proxy,
    sandbox_environment,
)
from nexus_agent.sandbox.model_gateway import (
    GatewayConfig,
    GatewayError,
    GatewayTarget,
    ModelGateway,
    Unauthorized,
)

from support.programs import requires_sandbox

KEY = "klucz-bramy-testowej"
ACCOUNT = "00000000-0000-0000-0000-00000000c0de"
EVENTS = b"event: message_start\ndata: {}\n\nevent: message_stop\ndata: {}\n\n"


@pytest.mark.parametrize(
    ("url", "expected"),
    [
        ("https://brama.example/", GatewayTarget("https", "brama.example", 443, "")),
        (
            "https://brama.example:8443/v1",
            GatewayTarget("https", "brama.example", 8443, "/v1"),
        ),
        ("http://127.0.0.1:9000", GatewayTarget("http", "127.0.0.1", 9000, "")),
    ],
)
def test_gateway_address_comes_from_settings(url: str, expected: GatewayTarget) -> None:
    assert GatewayTarget.parse(url) == expected


@pytest.mark.parametrize(
    "url",
    [
        "ftp://brama.example",
        "brama.example",
        "https://user:pass@brama.example",
        "https://b.e/?k=1",
    ],
)
def test_gateway_address_rejects_other_forms(url: str) -> None:
    with pytest.raises(GatewayError):
        GatewayTarget.parse(url)


def test_gateway_key_file_is_required(tmp_path: Path) -> None:
    with pytest.raises(GatewayError):
        model_gateway.read_key(None)
    empty = tmp_path / "key"
    empty.write_text("\n", encoding="utf-8")
    with pytest.raises(GatewayError):
        model_gateway.read_key(empty)
    empty.write_text(f"{KEY}\n", encoding="utf-8")
    assert model_gateway.read_key(empty) == KEY


def _config(url: str) -> GatewayConfig:
    return GatewayConfig(GatewayTarget.parse(url), KEY, ACCOUNT)


def test_request_gets_gateway_key_account_and_base_path() -> None:
    head = (
        "POST /v1/messages?beta=true HTTP/1.1\r\nHost: 127.0.0.1:3129\r\n"
        "Authorization: Bearer token-przebiegu\r\nx-nexus-account: inne-konto\r\n"
        "Connection: keep-alive\r\nContent-Type: application/json"
    )
    request = model_gateway.rewrite_request(
        head,
        token="token-przebiegu",
        config=_config("https://brama.example:8443/anthropic"),
    ).decode("latin-1")
    lines = request.split("\r\n")
    assert lines[0] == "POST /anthropic/v1/messages?beta=true HTTP/1.1"
    assert "Host: brama.example:8443" in lines
    assert f"Authorization: Bearer {KEY}" in lines
    assert f"x-nexus-account: {ACCOUNT}" in lines
    assert "Connection: close" in lines
    assert "Content-Type: application/json" in lines
    assert "token-przebiegu" not in request and "inne-konto" not in request
    assert request.endswith("\r\n\r\n")


@pytest.mark.parametrize(
    "credential",
    [
        "",
        "Authorization: Bearer inny-token",
        "x-api-key: inny-token",
        "Authorization: Basic eA==",
    ],
)
def test_request_without_run_token_is_refused(credential: str) -> None:
    head = "POST /v1/messages HTTP/1.1\r\nHost: x" + (
        f"\r\n{credential}" if credential else ""
    )
    with pytest.raises(Unauthorized):
        model_gateway.rewrite_request(
            head, token="token-przebiegu", config=_config("https://b.e")
        )


def test_api_key_header_is_accepted_as_run_token() -> None:
    head = "GET /v1/models HTTP/1.1\r\nx-api-key: token-przebiegu"
    request = model_gateway.rewrite_request(
        head, token="token-przebiegu", config=_config("https://b.e")
    )
    assert b"x-api-key" not in request.lower()


class _Upstream(http.server.BaseHTTPRequestHandler):
    """Brama testowa zapisuje żądania i odpowiada strumieniem zdarzeń SSE."""

    seen: ClassVar[list[dict[str, Any]]] = []

    def do_POST(self) -> None:
        body = self.rfile.read(int(self.headers.get("Content-Length", "0")))
        self.seen.append(
            {"path": self.path, "headers": dict(self.headers.items()), "body": body}
        )
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream")
        self.send_header("Content-Length", str(len(EVENTS)))
        self.end_headers()
        self.wfile.write(EVENTS)

    def log_message(self, *_: object) -> None:
        return


@pytest.fixture
def upstream() -> Iterator[str]:
    _Upstream.seen = []
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), _Upstream)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        yield f"http://127.0.0.1:{server.server_address[1]}/gw"
    finally:
        server.shutdown()


def _post(address: str, token: str) -> tuple[int, bytes]:
    request = urllib.request.Request(
        f"{address}/v1/messages",
        data=b'{"model": "m"}',
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
        },
        method="POST",
    )
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    try:
        with opener.open(request, timeout=10) as response:
            return response.status, response.read()
    except urllib.error.HTTPError as error:
        return error.code, error.read()


def test_relay_forwards_stream_with_gateway_key(upstream: str) -> None:
    with ModelGateway(_config(upstream)) as relay:
        assert relay.variables["ANTHROPIC_BASE_URL"] == relay.address
        assert KEY not in relay.variables.values()
        status, body = _post(relay.address, relay.token)
    assert (status, body) == (200, EVENTS)
    [seen] = _Upstream.seen
    assert seen["path"] == "/gw/v1/messages"
    assert seen["headers"]["Authorization"] == f"Bearer {KEY}"
    assert seen["headers"]["x-nexus-account"] == ACCOUNT
    assert seen["body"] == b'{"model": "m"}'


def test_relay_refuses_wrong_token_without_calling_gateway(upstream: str) -> None:
    with ModelGateway(_config(upstream)) as relay:
        status, _ = _post(relay.address, "obcy-token")
        assert relay.refusals == 1
    assert status == 401
    assert _Upstream.seen == []


def test_relay_reports_unreachable_gateway() -> None:
    with ModelGateway(_config("http://127.0.0.1:9")) as relay:
        status, _ = _post(relay.address, relay.token)
    assert status == 502


def test_join_exposes_gateway_inside_sandbox_on_fixed_port() -> None:
    join = network_proxy.Join(gateway=_config("https://brama.example"))
    try:
        variables = join.variables
        assert (
            variables["ANTHROPIC_BASE_URL"]
            == f"http://127.0.0.1:{model_gateway.GATEWAY_PORT}"
        )
        assert variables["ANTHROPIC_AUTH_TOKEN"] == join.gateway.token
        assert KEY not in variables.values()
        script = join.command(["/usr/bin/true"])[2]
        assert f"/dev/tcp/127.0.0.1/{model_gateway.GATEWAY_PORT}" in script
        assert str(join.directory / "g.sock") in script
    finally:
        join.close()
    assert not join.directory.exists()


@requires_sandbox
def test_process_in_sandbox_reaches_gateway_only_through_relay(
    upstream: str, tmp_path: Path
) -> None:
    """Proces w sandboxie bez sieci dochodzi do bramy przez relay i nie widzi klucza bramy."""
    with network_proxy.Join(gateway=_config(upstream)) as join:
        script = (
            'curl -sS -H "Authorization: Bearer $ANTHROPIC_AUTH_TOKEN" '
            "-H 'Content-Type: application/json' -d '{\"model\": \"m\"}' "
            '"$ANTHROPIC_BASE_URL/v1/messages"; '
            # Wzorzec powstaje z dwóch części w pliku, więc wiersz polecenia grep go nie zawiera.
            f"printf '%s%s' {KEY[:5]} {KEY[5:]} > wzorzec; "
            "grep -rqsFf wzorzec /proc/[0-9]*/environ /proc/[0-9]*/cmdline "
            "&& echo KLUCZ || echo BEZ-KLUCZA"
        )
        args = bwrap.command(
            bwrap_runtime.find_bwrap(),
            ["/usr/bin/bash", "-c", script],
            cwd=tmp_path,
            write=(tmp_path,),
            proxy=join,
            process_environment=sandbox_environment.base_environment(),
        )
        result = subprocess.run(
            args, capture_output=True, text=True, timeout=60, check=False
        )
    assert result.stdout.endswith("BEZ-KLUCZA\n"), result.stdout + result.stderr
    assert result.stdout.startswith(EVENTS.decode()), result.stdout + result.stderr
    [seen] = _Upstream.seen
    assert seen["headers"]["Authorization"] == f"Bearer {KEY}"
    assert seen["headers"]["x-nexus-account"] == ACCOUNT


def test_cli_environment_uses_gateway_instead_of_subscription_accounts(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    key_file = tmp_path / "gateway-key"
    key_file.write_text(KEY, encoding="utf-8")
    monkeypatch.setenv("ANTHROPIC_API_KEY", "z-serwera")
    monkeypatch.setenv("CLAUDE_CODE_OAUTH_TOKEN", "z-serwera")
    settings = Settings(
        data_dir=tmp_path / "data",
        claude_profile_dir=tmp_path / "profile",
        model_gateway_url="https://brama.example/anthropic/",
        model_gateway_key_file=key_file,
    )
    owner = uuid.UUID(ACCOUNT)
    environment = cli_environment(settings, tmp_path, owner=owner)
    assert environment["ANTHROPIC_BASE_URL"] == "https://brama.example/anthropic"
    assert environment["ANTHROPIC_AUTH_TOKEN"] == KEY
    assert environment["ANTHROPIC_CUSTOM_HEADERS"] == f"x-nexus-account: {ACCOUNT}"
    assert "CLAUDE_CODE_OAUTH_TOKEN" not in environment
    assert "ANTHROPIC_API_KEY" not in environment


def test_cli_environment_without_gateway_keeps_subscription_accounts(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("ANTHROPIC_BASE_URL", "https://obcy.example")
    settings = Settings(
        data_dir=tmp_path / "data", claude_profile_dir=tmp_path / "profile"
    )
    environment = cli_environment(settings, tmp_path)
    assert "ANTHROPIC_BASE_URL" not in environment
    assert "ANTHROPIC_AUTH_TOKEN" not in environment


# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
