# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           tools/release-pipeline/tests/gate/test_checks_pages.py
# Responsibility:   Implements test_checks_pages.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Kontrole „Dostępność”, „Lighthouse” i „Język tekstów publicznych”: dostępność, Lighthouse i język
na stronach z serwera podglądu."""

from __future__ import annotations

import json
import socket
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
from typing import ClassVar

import pytest

from nexus_releases.gate.checks import language as language_check
from nexus_releases.gate.checks.accessibility import lighthouse_config
from nexus_releases.gate.checks.language import page_text
from nexus_releases.gate.checks.pages import Pages

from .conftest import check_notes, check_result

VALID_PAGE = (
    '<!doctype html><html lang="pl"><head><meta charset="utf-8"><title>Probna</title>'
    '<meta name="viewport" content="width=device-width, initial-scale=1">'
    '<meta name="description" content="Strona próbna"></head>'
    "<body><main><h1>Witaj</h1><p>To jest strona próbna.</p></main></body></html>"
)
BAD_PAGE = (
    '<!doctype html><html lang="pl"><head><meta charset="utf-8"><title>Zła</title></head>'
    '<body><img src="x.png"><p style="color:#ccc;background:#fff">jasny tekst</p></body></html>'
)


def free_port() -> int:
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


def serve_pages(pages: dict[str, str], paths: list[str]) -> tuple[dict[str, str], str]:
    """Funkcja zwraca pliki witryny w `site/` i fragment `nexus-release.toml` z serwerem
    podglądu."""
    port = free_port()
    files = {f"site/{name}": content for name, content in pages.items()}
    items = ", ".join(f'"{s}"' for s in paths)
    extra = (
        f'\n[accessibility]\npaths = [{items}]\nbase_url = "http://127.0.0.1:{port}"\n'
        f'serve = "python3 -m http.server {port} --bind 127.0.0.1 --directory site"\n'
    )
    return files, extra


def test_accessibility_valid_page(create_repository, run_checks) -> None:
    files, extra = serve_pages({"index.html": VALID_PAGE}, ["/index.html"])
    report = run_checks(create_repository(files, ["web"], extra), 21)
    assert check_result(report, 21) == "green", check_notes(report, 21)


def test_accessibility_violations_serious_and_critical(create_repository, run_checks) -> None:
    files, extra = serve_pages(
        {"index.html": VALID_PAGE, "bad.html": BAD_PAGE}, ["/index.html", "/bad.html"]
    )
    report = run_checks(create_repository(files, ["web"], extra), 21)
    assert check_result(report, 21) == "red"
    text = check_notes(report, 21)
    assert "image-alt" in text
    assert "color-contrast" in text
    assert "pa11y-ci" in text


def test_accessibility_without_paths_is_skipped(create_repository, run_checks) -> None:
    extra = "\n[accessibility]\npaths = []\n"
    report = run_checks(create_repository({"a.txt": "x\n"}, ["web"], extra), 21, 22, 23)
    assert [check_result(report, n) for n in (21, 22, 23)] == ["skipped"] * 3


def test_preview_server_that_does_not_start(create_repository, run_checks) -> None:
    extra = '\n[accessibility]\npaths = ["/"]\nbase_url = "http://127.0.0.1:9"\nserve = "false"\n'
    report = run_checks(create_repository({"a.txt": "x\n"}, ["web"], extra), 21)
    assert check_result(report, 21) == "red"
    assert "nie odpowiada" in check_notes(report, 21)


def test_preview_port_taken_before_start(create_repository, run_checks) -> None:
    server = HTTPServer(("127.0.0.1", 0), BaseHTTPRequestHandler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        port = server.server_port
        extra = (
            f'\n[accessibility]\npaths = ["/"]\nbase_url = "http://127.0.0.1:{port}"\n'
            f'serve = "python3 -m http.server {port} --bind 127.0.0.1"\n'
        )
        report = run_checks(create_repository({"a.txt": "x\n"}, ["web"], extra), 21)
    finally:
        server.shutdown()
        server.server_close()
    assert check_result(report, 21) == "red"
    assert "port zajmuje inny proces" in check_notes(report, 21)


def test_lighthouse_perfect_page(create_repository, run_checks) -> None:
    files, extra = serve_pages({"index.html": VALID_PAGE}, ["/index.html"])
    extra += 'public_paths = ["/index.html"]\n'
    report = run_checks(create_repository(files, ["web"], extra), 22)
    assert check_result(report, 22) == "green", check_notes(report, 22)


def test_lighthouse_poor_page(create_repository, run_checks) -> None:
    files, extra = serve_pages({"bad.html": BAD_PAGE}, ["/bad.html"])
    report = run_checks(create_repository(files, ["web"], extra), 22)
    assert check_result(report, 22) == "red"


def test_lighthouse_thresholds_app_and_website() -> None:
    label = Pages("http://127.0.0.1:1", ("/a", "/b"), ("/a",), None)

    class Context:
        def __init__(self, identifier: str) -> None:
            self.release = {"id": identifier}

    def assertions(identifier: str) -> list[dict]:
        config = lighthouse_config(Context(identifier), label)  # type: ignore[arg-type]
        return config["ci"]["assert"]["assertMatrix"]  # type: ignore[index]

    app = assertions("identity")
    assert app[0]["assertions"]["categories:performance"][1]["minScore"] == 0.85
    assert "categories:seo" not in app[0]["assertions"]
    assert len(app) == 2
    assert app[1]["assertions"]["categories:seo"][1]["minScore"] == 0.90
    website = assertions("website")
    assert website[0]["assertions"]["categories:accessibility"][1]["minScore"] == 1.0
    assert len(website) == 3


def test_page_text_skips_scripts_and_code() -> None:
    html = (
        "<p>Dzień dobry</p><script>var x = 1;</script><pre>kod</pre><style>p{}</style><b>świat</b>"
    )
    assert page_text(html) == "Dzień dobry\nświat"


class _LanguageServiceHandler(BaseHTTPRequestHandler):
    response: ClassVar[dict] = {"matches": []}

    def do_POST(self) -> None:
        content = json.dumps(type(self).response).encode()
        self.send_response(200)
        self.send_header("Content-Length", str(len(content)))
        self.end_headers()
        self.wfile.write(content)

    def log_message(self, *_arguments: object) -> None:
        return


@pytest.fixture
def languagetool(monkeypatch: pytest.MonkeyPatch):
    server = HTTPServer(("127.0.0.1", 0), _LanguageServiceHandler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    monkeypatch.setenv("DANACO_NEXUS_2_RELEASES_LANGUAGETOOL_URL", f"http://127.0.0.1:{server.server_port}")
    yield _LanguageServiceHandler
    server.shutdown()
    server.server_close()
    _LanguageServiceHandler.response = {"matches": []}


ERROR = {
    "matches": [
        {"rule": {"id": "MORFOLOGIK"}, "message": "Literówka", "context": {"text": "zle slowo"}}
    ]
}


def test_language_without_errors(create_repository, run_checks, languagetool) -> None:
    files, extra = serve_pages({"index.html": VALID_PAGE}, ["/index.html"])
    report = run_checks(create_repository(files, ["web"], extra), 23, event="push")
    assert check_result(report, 23) == "green", check_notes(report, 23)


@pytest.mark.parametrize(("event", "expected"), [("pr", "green"), ("push", "red")])
def test_language_errors_are_warning_in_pr_and_error_on_push(
    create_repository, run_checks, languagetool, event, expected
) -> None:
    languagetool.response = ERROR
    files, extra = serve_pages({"index.html": VALID_PAGE}, ["/index.html"])
    report = run_checks(create_repository(files, ["web"], extra), 23, event=event)
    assert check_result(report, 23) == expected
    assert "MORFOLOGIK" in check_notes(report, 23)


@pytest.mark.parametrize(("event", "expected"), [("pr", "green"), ("push", "red")])
def test_language_service_unavailable(
    create_repository, run_checks, monkeypatch, event, expected
) -> None:
    monkeypatch.setenv("DANACO_NEXUS_2_RELEASES_LANGUAGETOOL_URL", f"http://127.0.0.1:{free_port()}")
    files, extra = serve_pages({"index.html": VALID_PAGE}, ["/index.html"])
    report = run_checks(create_repository(files, ["web"], extra), 23, event=event)
    assert check_result(report, 23) == expected
    assert "niedostępna" in check_notes(report, 23)


def test_language_default_service_is_local_languagetool() -> None:
    assert language_check.SERVICE_URL == "http://127.0.0.1:8081"


def test_language_without_variable_uses_default_service(
    create_repository, run_checks, monkeypatch
) -> None:
    default = f"http://127.0.0.1:{free_port()}"
    monkeypatch.delenv("DANACO_NEXUS_2_RELEASES_LANGUAGETOOL_URL", raising=False)
    monkeypatch.setattr(language_check, "SERVICE_URL", default)
    files, extra = serve_pages({"index.html": VALID_PAGE}, ["/index.html"])
    report = run_checks(create_repository(files, ["web"], extra), 23, event="pr")
    assert f"usługa {default} niedostępna" in check_notes(report, 23)

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
