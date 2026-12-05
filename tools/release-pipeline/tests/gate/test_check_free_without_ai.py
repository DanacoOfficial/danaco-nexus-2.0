# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           tools/release-pipeline/tests/gate/test_check_free_without_ai.py
# Responsibility:   Implements test_check_free_without_ai.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Kontrola „Zależności Free bez AI”: Free bez AI."""

from __future__ import annotations

import json

import pytest

from nexus_releases.gate.checks.free_without_ai import layer3_ports
from nexus_releases.gate.config import DEFAULT_FREE_LIST

from .conftest import check_notes, check_result

PROFILES = ["python", "free"]


def uv_lock(*packages: str) -> str:
    entries = "".join(
        f'\n[[package]]\nname = "{name}"\nversion = "1.0"\n'
        'source = { registry = "https://pypi.org/simple" }\n'
        for name in packages
    )
    return 'version = 1\nrequires-python = "==3.12.*"\n' + entries


def test_clean_free_repository(create_repository, run_checks) -> None:
    repo = create_repository({"uv.lock": uv_lock("requests")}, PROFILES)
    report = run_checks(repo, 6)
    assert check_result(report, 6) == "green", check_notes(report, 6)
    assert report.checks[0].counts["packages"] == 1


def test_transitive_dependency_fastembed(create_repository, run_checks) -> None:
    repo = create_repository({"uv.lock": uv_lock("requests", "fastembed")}, PROFILES)
    report = run_checks(repo, 6)
    assert check_result(report, 6) == "red"
    assert "fastembed" in check_notes(report, 6)


@pytest.mark.parametrize("name", ["langchain-openai", "Llama_Index-core", "anthropic"])
def test_python_name_patterns(create_repository, run_checks, name) -> None:
    report = run_checks(create_repository({"uv.lock": uv_lock(name)}, PROFILES), 6)
    assert check_result(report, 6) == "red"


def test_npm_package_from_list(create_repository, run_checks) -> None:
    lock = {
        "lockfileVersion": 3,
        "packages": {"": {}, "node_modules/@anthropic-ai/sdk": {"version": "1.0.0"}},
    }
    repo = create_repository({"package-lock.json": json.dumps(lock)}, ["node", "free"])
    assert check_result(run_checks(repo, 6), 6) == "red"


def test_layer3_url_in_template_file(create_repository, run_checks) -> None:
    repo = create_repository(
        {".env.example": "AGENT_URL=https://agent.danaco-nexus.pl\n"}, PROFILES
    )
    report = run_checks(repo, 6)
    assert check_result(report, 6) == "red"
    assert "agent.danaco-nexus.pl" in check_notes(report, 6)


def test_beta_url_and_layer3_port(create_repository, run_checks) -> None:
    files = {
        "config/a.yaml": "url: https://memory.beta.danaco-nexus.pl\n",
        "deploy/b.toml": 'address = "127.0.0.1:9375"\n',
        ".env.example": "PATH_PREFIX=/api/ai/v1/czat\n",
    }
    text = check_notes(run_checks(create_repository(files, PROFILES), 6), 6)
    assert "memory.beta.danaco-nexus.pl" in text
    assert ":9375" in text
    assert "/api/ai/v1" in text


def test_regular_host_url_passes(create_repository, run_checks) -> None:
    repo = create_repository(
        {".env.example": "URL=https://api.danaco-nexus.pl\nPORT=9201\n"}, PROFILES
    )
    assert check_result(run_checks(repo, 6), 6) == "green"


def test_premium_repository_skips_checks(create_repository, run_checks) -> None:
    repo = create_repository({"uv.lock": uv_lock("anthropic")}, PROFILES)
    (repo / "nexus-release.toml").write_text(
        (repo / "nexus-release.toml").read_text().replace('"free"\nkinds', '"premium"\nkinds'),
        encoding="utf-8",
    )
    assert check_result(run_checks(repo, 6, local=True), 6) == "skipped"


def test_package_from_published_premium_layer_is_forbidden(
    create_repository, run_checks, tmp_path
) -> None:
    published = tmp_path / "published.jsonl"
    published.write_text(
        json.dumps(
            {
                "ecosystem": "python",
                "name": "nexus-agent-core",
                "version": "1.0",
                "layer": "premium",
                "withdrawn": False,
            }
        )
        + "\n",
        encoding="utf-8",
    )
    repo = create_repository({"uv.lock": uv_lock("nexus-agent-core")}, PROFILES)
    report = run_checks(repo, 6, published_jsonl=published)
    assert check_result(report, 6) == "red"


def _list_with_exception(tmp_path, exception):
    items = json.loads(DEFAULT_FREE_LIST.read_text(encoding="utf-8"))
    items["exceptions"] = [exception]
    file = tmp_path / "list.json"
    file.write_text(json.dumps(items), encoding="utf-8")
    return file


@pytest.mark.parametrize(
    ("extra", "expected"),
    [
        ({"until": "2999-01-01"}, "green"),
        ({}, "red"),
        ({"until": "2020-01-01"}, "red"),
    ],
)
def test_exception_requires_deadline(
    create_repository, run_checks, tmp_path, extra, expected
) -> None:
    exception = {"repository": "nexus-sample", "package": "fastembed", "reason": "przegląd"} | extra
    repo = create_repository({"uv.lock": uv_lock("fastembed")}, PROFILES)
    report = run_checks(repo, 6, free_list=_list_with_exception(tmp_path, exception))
    assert check_result(report, 6) == expected, check_notes(report, 6)


def test_layer3_ports_cover_nine_blocks() -> None:
    assert len(layer3_ports()) == 90
    assert 9370 in layer3_ports()
    assert 9459 in layer3_ports()

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
