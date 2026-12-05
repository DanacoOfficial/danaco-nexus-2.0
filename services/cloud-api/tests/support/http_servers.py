# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/cloud-api/tests/support/http_servers.py
# Responsibility:   Implements http_servers.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Lokalne serwery HTTP dla testów: wystawca tokenów (JWKS) i Nextcloud (`status.php`, WebDAV)."""

import base64
import json
import threading
from collections.abc import Callable
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any

Reply = tuple[int, dict[str, str], bytes]
Handler = Callable[[str, str, dict[str, str], bytes], Reply]


class LocalServer:
    def __init__(self, handler: Handler) -> None:
        outer = handler

        class Request(BaseHTTPRequestHandler):
            def _serve(self) -> None:
                length = int(self.headers.get("Content-Length") or 0)
                body = self.rfile.read(length) if length else b""
                headers = {k.lower(): v for k, v in self.headers.items()}
                status, reply_headers, payload = outer(self.command, self.path, headers, body)
                self.send_response(status)
                for name, value in reply_headers.items():
                    self.send_header(name, value)
                self.send_header("Content-Length", str(len(payload)))
                self.end_headers()
                self.wfile.write(payload)

            do_GET = do_PUT = do_DELETE = _serve

            def log_message(self, *_: Any) -> None:
                return

        self._server = ThreadingHTTPServer(("127.0.0.1", 0), Request)
        self.url = f"http://127.0.0.1:{self._server.server_address[1]}"
        self._thread = threading.Thread(target=self._server.serve_forever, daemon=True)

    def start(self) -> None:
        self._thread.start()

    def stop(self) -> None:
        self._server.shutdown()
        self._server.server_close()


def _json(status: int, document: Any) -> Reply:
    return status, {"Content-Type": "application/json"}, json.dumps(document).encode()


class FakeIdentity:
    """Wystawia JWKS pod `/.well-known/jwks.json`; `available = False` odpowiada 503."""

    def __init__(self, jwks: dict[str, Any]) -> None:
        self.jwks = jwks
        self.available = True
        self.server = LocalServer(self._handle)

    def _handle(self, method: str, path: str, headers: dict[str, str], body: bytes) -> Reply:
        if path != "/.well-known/jwks.json" or not self.available:
            return _json(503 if path == "/.well-known/jwks.json" else 404, {})
        return _json(200, self.jwks)


class FakeNextcloud:
    """Klasa udaje `status.php` ze stanem do przestawiania i WebDAV z jednym kontem (Basic)."""

    def __init__(self, user: str, password: str) -> None:
        self.installed = True
        self.maintenance = False
        self.accept_writes = True
        self.files: dict[str, bytes] = {}
        self._token = base64.b64encode(f"{user}:{password}".encode()).decode()
        self._prefix = f"/remote.php/dav/files/{user}/"
        self.server = LocalServer(self._handle)

    def _handle(self, method: str, path: str, headers: dict[str, str], body: bytes) -> Reply:
        if path == "/status.php":
            return _json(200, {"installed": self.installed, "maintenance": self.maintenance})
        if (
            not path.startswith(self._prefix)
            or headers.get("authorization") != f"Basic {self._token}"
        ):
            return 401, {}, b""
        name = path.removeprefix(self._prefix)
        if method == "PUT":
            if not self.accept_writes:
                return 507, {}, b""
            self.files[name] = body
            return 201, {}, b""
        if method == "GET":
            return (200, {}, self.files[name]) if name in self.files else (404, {}, b"")
        self.files.pop(name, None)
        return 204, {}, b""

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
