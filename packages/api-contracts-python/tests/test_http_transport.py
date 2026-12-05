# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/api-contracts-python/tests/test_http_transport.py
# Responsibility:   Implements test_http_transport.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
import json
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import parse_qs

import pytest
from nexus_api_contracts import http_transport


class Handler(BaseHTTPRequestHandler):
    def _reply(self, payload):
        body = json.dumps(payload).encode()
        self.send_response(200)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        self._reply({"keys": []})

    def do_POST(self):
        length = int(self.headers["Content-Length"])
        self._reply(parse_qs(self.rfile.read(length).decode()))

    def log_message(self, *args):
        return None


@pytest.fixture
def server_url():
    server = HTTPServer(("127.0.0.1", 0), Handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    yield f"http://127.0.0.1:{server.server_port}"
    server.shutdown()
    server.server_close()


@pytest.mark.parametrize(
    "url",
    ["http://identity.example/jwks", "ftp://127.0.0.1/x", "file:///etc/passwd", "https:///x"],
)
def test_unsafe_urls_are_rejected(url):
    with pytest.raises(http_transport.InsecureUrlError):
        http_transport.require_safe_url(url)


@pytest.mark.parametrize("url", ["https://identity.example/jwks", "http://127.0.0.1:1/x"])
def test_https_and_loopback_urls_are_accepted(url):
    http_transport.require_safe_url(url)


def test_get_json_and_post_form_round_trip(server_url):
    assert http_transport.get_json(server_url) == {"keys": []}
    assert http_transport.post_form(server_url, {"grant_type": "client_credentials"}) == {
        "grant_type": ["client_credentials"]
    }

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
