# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           tools/release-pipeline/tests/gate/test_check_internal_packages.py
# Responsibility:   Implements test_check_internal_packages.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Kontrola „Źródło pakietów wewnętrznych”: źródło pakietów wewnętrznych."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from .conftest import check_notes, check_result

PYPROJECT = """\
[project]
name = "sample"
requires-python = "==3.12.*"

[[tool.uv.index]]
name = "nexus"
url = "http://python-index.example.test/simple/"
explicit = true

[tool.uv.sources]
nexus-api-contracts = { index = "nexus" }
"""
CHECKSUM = "a" * 64
DIFFERENT_CHECKSUM = "b" * 64
INTEGRITY = "sha512-AAAA"


def uv_lock(source: str = "http://python-index.example.test/simple/", checksum: str = CHECKSUM) -> str:
    return (
        'version = 1\n\n[[package]]\nname = "nexus-api-contracts"\nversion = "1.2.0"\n'
        f'source = {{ registry = "{source}" }}\n'
        f'wheels = [{{ url = "http://python-index.example.test/x.whl", hash = "sha256:{checksum}" }}]\n'
    )


def package_lock(resolved: str, integrity: str = INTEGRITY) -> str:
    return json.dumps(
        {
            "lockfileVersion": 3,
            "packages": {
                "": {},
                "node_modules/@nexus/design-tokens": {
                    "version": "2.0.0",
                    "resolved": resolved,
                    "integrity": integrity,
                },
            },
        }
    )


def pnpm_lock(tarball: str) -> str:
    return (
        "lockfileVersion: '9.0'\n\npackages:\n\n  '@nexus/design-tokens@2.0.0':\n"
        f"    resolution: {{integrity: {INTEGRITY}, tarball: {tarball}}}\n"
    )


@pytest.fixture
def published(tmp_path: Path) -> Path:
    file = tmp_path / "published.jsonl"
    lines = [
        {
            "ecosystem": "python",
            "name": "nexus-api-contracts",
            "version": "1.2.0",
            "sha256": CHECKSUM,
            "layer": "foundation",
            "withdrawn": False,
        },
        {
            "ecosystem": "npm",
            "name": "@nexus/design-tokens",
            "version": "2.0.0",
            "integrity": INTEGRITY,
            "layer": "foundation",
            "withdrawn": False,
        },
    ]
    file.write_text("\n".join(json.dumps(w) for w in lines) + "\n", encoding="utf-8")
    return file


def python_repo(create, lock: str, pyproject: str = PYPROJECT) -> Path:
    return create({"pyproject.toml": pyproject, "uv.lock": lock}, ["python"])


def node_repo(create, lock: dict[str, str], npmrc: str | None = None) -> Path:
    files = dict(lock)
    if npmrc is not None:
        files[".npmrc"] = npmrc
    return create(files, ["node"])


NPMRC = "@nexus:registry=http://npm-registry.example.test/\n"
RESOLVED = "http://npm-registry.example.test/@nexus/design-tokens/-/design-tokens-2.0.0.tgz"


def test_python_consistent(create_repository, run_checks, published) -> None:
    report = run_checks(python_repo(create_repository, uv_lock()), 28, published_jsonl=published)
    assert check_result(report, 28) == "green", check_notes(report, 28)


def test_python_checksum_different_than_in_register(
    create_repository, run_checks, published
) -> None:
    repo = python_repo(create_repository, uv_lock(checksum=DIFFERENT_CHECKSUM))
    report = run_checks(repo, 28, published_jsonl=published)
    assert check_result(report, 28) == "red"
    assert "sumę inną" in check_notes(report, 28)


def test_python_package_from_public_index(create_repository, run_checks, published) -> None:
    repo = python_repo(create_repository, uv_lock(source="https://pypi.org/simple"))
    report = run_checks(repo, 28, published_jsonl=published)
    assert check_result(report, 28) == "red"
    assert "zamiast z rejestru" in check_notes(report, 28)


@pytest.mark.parametrize(
    ("change", "fragment"),
    [
        ('name = "nexus"', "brak `[[tool.uv.index]]"),
        ("explicit = true", "bez `explicit = true`"),
        ("python-index.example.test", "adres inny"),
        ('nexus-api-contracts = { index = "nexus" }', "bez `[tool.uv.sources]"),
    ],
)
def test_python_config_index(create_repository, run_checks, published, change, fragment) -> None:
    pyproject = PYPROJECT.replace(change, "x" if change.endswith(".test") else "")
    report = run_checks(
        python_repo(create_repository, uv_lock(), pyproject), 28, published_jsonl=published
    )
    assert check_result(report, 28) == "red"
    assert fragment in check_notes(report, 28)


def test_node_package_lock_consistent(create_repository, run_checks, published) -> None:
    repo = node_repo(create_repository, {"package-lock.json": package_lock(RESOLVED)}, NPMRC)
    report = run_checks(repo, 28, published_jsonl=published)
    assert check_result(report, 28) == "green", check_notes(report, 28)


def test_node_pnpm_from_registry_npmjs(create_repository, run_checks, published) -> None:
    tarball = "https://registry.npmjs.org/@nexus/design-tokens/-/design-tokens-2.0.0.tgz"
    repo = node_repo(create_repository, {"pnpm-lock.yaml": pnpm_lock(tarball)}, NPMRC)
    report = run_checks(repo, 28, published_jsonl=published)
    assert check_result(report, 28) == "red"
    assert "registry.npmjs.org" in check_notes(report, 28)


def test_node_pnpm_consistent(create_repository, run_checks, published) -> None:
    repo = node_repo(create_repository, {"pnpm-lock.yaml": pnpm_lock(RESOLVED)}, NPMRC)
    report = run_checks(repo, 28, published_jsonl=published)
    assert check_result(report, 28) == "green", check_notes(report, 28)


def test_node_missing_npmrc_line(create_repository, run_checks, published) -> None:
    repo = node_repo(create_repository, {"package-lock.json": package_lock(RESOLVED)})
    report = run_checks(repo, 28, published_jsonl=published)
    assert "brak wiersza" in check_notes(report, 28)


def test_node_package_lock_without_resolved_from_registry(
    create_repository, run_checks, published
) -> None:
    repo = node_repo(create_repository, {"package-lock.json": package_lock("")}, NPMRC)
    assert check_result(run_checks(repo, 28, published_jsonl=published), 28) == "red"


def test_node_integrity_differs_from_register(create_repository, run_checks, published) -> None:
    repo = node_repo(
        create_repository, {"package-lock.json": package_lock(RESOLVED, "sha512-ZZZZ")}, NPMRC
    )
    assert "sumę inną" in check_notes(run_checks(repo, 28, published_jsonl=published), 28)


def test_candidate_outside_register_is_warning_in_pr_and_error_on_push(
    create_repository, run_checks, tmp_path
) -> None:
    empty = tmp_path / "empty.jsonl"
    empty.write_text("", encoding="utf-8")
    repo = python_repo(create_repository, uv_lock())
    pr = run_checks(repo, 28, published_jsonl=empty, event="pr")
    assert check_result(pr, 28) == "green"
    assert "ostrzeżenie" in check_notes(pr, 28)
    assert check_result(run_checks(repo, 28, published_jsonl=empty, event="push"), 28) == "red"


def test_push_without_register_is_red(create_repository, run_checks) -> None:
    repo = python_repo(create_repository, uv_lock())
    assert check_result(run_checks(repo, 28, event="push"), 28) == "red"


def test_withdrawn_version_is_not_released(create_repository, run_checks, published) -> None:
    line = {
        "ecosystem": "python",
        "name": "nexus-api-contracts",
        "version": "1.2.0",
        "sha256": CHECKSUM,
        "layer": "foundation",
        "withdrawn": True,
    }
    with published.open("a", encoding="utf-8") as file:
        file.write(json.dumps(line) + "\n")
    repo = python_repo(create_repository, uv_lock())
    assert check_result(run_checks(repo, 28, published_jsonl=published, event="push"), 28) == "red"

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
