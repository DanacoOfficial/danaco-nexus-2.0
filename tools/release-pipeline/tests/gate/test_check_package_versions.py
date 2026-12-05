# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           tools/release-pipeline/tests/gate/test_check_package_versions.py
# Responsibility:   Implements test_check_package_versions.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Kontrola „Niezmienność wersji pakietu”: niezmienność wersji pakietu wobec rejestru."""

from __future__ import annotations

import base64
import hashlib
import json
import subprocess
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from typing import ClassVar

import pytest

from nexus_releases.gate.checks.package_versions import _ordering_note

from .conftest import check_notes, check_result

PROFILE = ["package"]
PACKAGE_JSON = '{"name": "@nexus/probny", "version": "1.2.0", "files": []}\n'
PYPROJECT = (
    '[project]\nname = "nexus-probny"\nversion = "1.2.0"\nrequires-python = ">=3.12"\n\n'
    '[build-system]\nrequires = ["hatchling"]\nbuild-backend = "hatchling.build"\n\n'
    '[tool.hatch.build.targets.wheel]\npackages = ["nexus_probny"]\n'
)


class _RegistryHandler(BaseHTTPRequestHandler):
    responses: ClassVar[dict[str, tuple[int, bytes]]] = {}

    def do_GET(self) -> None:
        code, content = type(self).responses.get(self.path.split("?")[0], (404, b"{}"))
        self.send_response(code)
        self.send_header("Content-Type", "application/json" if content[:1] == b"{" else "text/html")
        self.send_header("Content-Length", str(len(content)))
        self.end_headers()
        self.wfile.write(content)

    def log_message(self, *_arguments: object) -> None:
        return


@pytest.fixture
def releases_dir(monkeypatch: pytest.MonkeyPatch):
    server = HTTPServer(("127.0.0.1", 0), _RegistryHandler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    url = f"http://127.0.0.1:{server.server_port}"
    monkeypatch.setenv("DANACO_NEXUS_2_RELEASES_NPM_REGISTRY", url + "/")
    monkeypatch.setenv("DANACO_NEXUS_2_RELEASES_PYTHON_INDEX", url + "/simple/")
    _RegistryHandler.responses = {}
    yield _RegistryHandler
    server.shutdown()
    server.server_close()


def packument(versions: dict[str, str]) -> bytes:
    items = {
        w: {"name": "@nexus/probny", "version": w, "dist": {"integrity": checksum, "tarball": "x"}}
        for w, checksum in versions.items()
    }
    return json.dumps(
        {"name": "@nexus/probny", "dist-tags": {"latest": max(versions)}, "versions": items}
    ).encode()


def built_integrity(tmp_path: Path) -> str:
    directory = tmp_path / "pakowanie"
    directory.mkdir()
    (directory / "package.json").write_text(PACKAGE_JSON, encoding="utf-8")
    npm_result = subprocess.run(
        ["npm", "pack", "--silent", "--pack-destination", str(directory)],
        cwd=directory,
        capture_output=True,
        text=True,
        check=True,
    )
    file = directory / npm_result.stdout.strip().splitlines()[-1]
    return "sha512-" + base64.b64encode(hashlib.sha512(file.read_bytes()).digest()).decode()


def repo_npm(create) -> Path:
    extra = '\n[[packages]]\necosystem = "npm"\npath = "."\nname = "@nexus/probny"\n'
    return create({"package.json": PACKAGE_JSON}, PROFILE, extra)


def test_npm_new_version_is_green(create_repository, run_checks, releases_dir) -> None:
    report = run_checks(repo_npm(create_repository), 29)
    assert check_result(report, 29) == "green", check_notes(report, 29)


def test_npm_same_checksum(create_repository, run_checks, releases_dir, tmp_path) -> None:
    releases_dir.responses["/@nexus%2fprobny"] = (
        200,
        packument({"1.2.0": built_integrity(tmp_path)}),
    )
    report = run_checks(repo_npm(create_repository), 29)
    assert check_result(report, 29) == "green", check_notes(report, 29)


def test_npm_different_checksum_same_version(create_repository, run_checks, releases_dir) -> None:
    releases_dir.responses["/@nexus%2fprobny"] = (200, packument({"1.2.0": "sha512-OTHER"}))
    report = run_checks(repo_npm(create_repository), 29)
    assert check_result(report, 29) == "red"
    assert "inna zawartość" in check_notes(report, 29)


def test_npm_version_lower_than_published(create_repository, run_checks, releases_dir) -> None:
    releases_dir.responses["/@nexus%2fprobny"] = (200, packument({"1.3.0": "sha512-X"}))
    report = run_checks(repo_npm(create_repository), 29)
    assert check_result(report, 29) == "red"
    assert "niższa niż opublikowana 1.3.0" in check_notes(report, 29)


def test_npm_higher_major_branch_does_not_block(
    create_repository, run_checks, releases_dir
) -> None:
    releases_dir.responses["/@nexus%2fprobny"] = (200, packument({"2.0.0": "sha512-X"}))
    assert check_result(run_checks(repo_npm(create_repository), 29), 29) == "green"


@pytest.mark.parametrize(("event", "expected"), [("pr", "green"), ("push", "red")])
def test_registry_unavailable(create_repository, run_checks, monkeypatch, event, expected) -> None:
    monkeypatch.setenv("DANACO_NEXUS_2_RELEASES_NPM_REGISTRY", "http://127.0.0.1:9/")
    report = run_checks(repo_npm(create_repository), 29, event=event)
    assert check_result(report, 29) == expected
    assert "niedostępny" in check_notes(report, 29)


def test_without_packages_is_skipped(create_repository, run_checks) -> None:
    assert check_result(run_checks(create_repository({"a": "x\n"}, PROFILE), 29), 29) == "skipped"


def test_version_comparison() -> None:
    assert _ordering_note("p", "1.2.0", ["1.10.0"]) is not None
    assert _ordering_note("p", "1.2.0", ["1.2.0", "0.9.0", "2.5.0"]) is None


def repo_python(create) -> Path:
    extra = '\n[[packages]]\necosystem = "python"\npath = "."\nname = "nexus-probny"\n'
    files = {"pyproject.toml": PYPROJECT, "nexus_probny/__init__.py": "x = 1\n"}
    return create(files, PROFILE, extra)


def index(version: str, checksum: str) -> bytes:
    wheel = f"nexus_probny-{version}-py3-none-any.whl"
    return f'<html><a href="../../pliki/{wheel}#sha256={checksum}">{wheel}</a></html>'.encode()


def test_python_new_version(create_repository, run_checks, releases_dir) -> None:
    report = run_checks(repo_python(create_repository), 29)
    assert check_result(report, 29) == "green", check_notes(report, 29)


def test_python_different_checksum_wheel(create_repository, run_checks, releases_dir) -> None:
    releases_dir.responses["/simple/nexus-probny/"] = (200, index("1.2.0", "0" * 64))
    report = run_checks(repo_python(create_repository), 29)
    assert check_result(report, 29) == "red"
    assert "inna zawartość niż w indeksie" in check_notes(report, 29)


def test_python_version_lower(create_repository, run_checks, releases_dir) -> None:
    releases_dir.responses["/simple/nexus-probny/"] = (200, index("1.4.0", "1" * 64))
    report = run_checks(repo_python(create_repository), 29)
    assert "niższa niż opublikowana 1.4.0" in check_notes(report, 29)

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
