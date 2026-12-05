# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           tools/release-pipeline/tests/gate/test_sample_repository.py
# Responsibility:   Implements test_sample_repository.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Repozytorium próbne: czyste przechodzi kontrolę jakości, a każdy z 11 błędów ją zatrzymuje
właściwą kontrolą."""

from __future__ import annotations

import re
import subprocess
from collections.abc import Callable
from pathlib import Path

import pytest

from nexus_releases.gate.engine import run_gate
from nexus_releases.gate.result import GREEN, RED, Report

from .conftest import RepositoryFactory, git
from .sample_repository import (
    PROFILES,
    ROOT,
    SEMGREP_RULE,
    Environment,
    SampleBase,
    build_sample_base,
    checksum_differs_from_register,
    clean_files,
    deselected_test,
    extensionless_script_with_error,
    fastembed_transitive,
    layer3_url_in_template,
    nexus_package_from_public_registry,
    nvmrc_24,
    python_version_313,
    requires_python_range,
    secret_leak,
    vulnerable_dependency_in_second_lockfile,
    write_published_register,
)


@pytest.fixture(scope="module")
def sample_base(tmp_path_factory: pytest.TempPathFactory) -> SampleBase:
    return build_sample_base(tmp_path_factory.mktemp("sample_base"))


CHECKS_RUN_IN_SAMPLE = {
    1,
    2,
    3,
    4,
    5,
    6,
    7,
    8,
    9,
    10,
    11,
    14,
    16,
    17,
    18,
    19,
    27,
    28,
    30,
    31,
    32,
}
Mutation = Callable[[dict[str, str], SampleBase, Environment], None]
# Każda krotka zawiera zmianę, kontrolę właściwą i kontrole towarzyszące niezależne od zmiany pliku.
CASES: dict[str, tuple[Mutation, int, frozenset[int]]] = {
    "secret_leak": (secret_leak, 3, frozenset()),
    "podatna zależność w drugiej blokadzie": (
        vulnerable_dependency_in_second_lockfile,
        5,
        frozenset(),
    ),
    "skrypt bez .sh z błędem shellcheck": (extensionless_script_with_error, 14, frozenset()),
    "odznaczony test": (deselected_test, 17, frozenset()),
    "requires-python zakresem": (requires_python_range, 1, frozenset()),
    ".python-version 3.13": (python_version_313, 1, frozenset({4})),
    ".nvmrc 24": (nvmrc_24, 1, frozenset()),
    "fastembed przechodnio": (fastembed_transitive, 6, frozenset()),
    "adres warstwy 3 w .env.example": (layer3_url_in_template, 6, frozenset()),
    "pakiet @nexus z registry.npmjs.org": (nexus_package_from_public_registry, 28, frozenset({4})),
    "suma inna niż w wykazie wydanych": (checksum_differs_from_register, 28, frozenset()),
}


@pytest.fixture(autouse=True)
def semgrep_rules(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    file = tmp_path / "rules.yaml"
    file.write_text(SEMGREP_RULE, encoding="utf-8")
    monkeypatch.setenv("DANACO_NEXUS_2_RELEASES_SEMGREP_CONFIGS", str(file))


def server_tool_versions(file: Path) -> Path:
    """Funkcja tworzy kopię `tool-versions.toml` z wersją `pnpm` zainstalowaną w środowisku
    testu."""
    installed = subprocess.run(
        ["pnpm", "--version"], check=True, capture_output=True, text=True
    ).stdout.strip()
    content = (ROOT / "config" / "tool-versions.toml").read_text(encoding="utf-8")
    file.write_text(
        re.sub(r'(?m)^pnpm = "[^"]*"', f'pnpm = "{installed}"', content), encoding="utf-8"
    )
    return file


def full_run(
    create: RepositoryFactory,
    sample_base: SampleBase,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    change: Mutation | None,
) -> Report:
    files = clean_files(sample_base)
    environment = Environment(checksum_in_register=sample_base.wheel_checksum)
    if change is not None:
        change(files, sample_base, environment)
    repo = create(files, PROFILES)
    git(repo, "update-ref", "refs/remotes/origin/main", "HEAD")
    for name, value in environment.variables.items():
        monkeypatch.setenv(name, value)
    register = write_published_register(
        tmp_path / "published.jsonl", environment.checksum_in_register
    )
    report = run_gate(
        repo,
        event="pr",
        published_jsonl=register,
        tool_versions=server_tool_versions(tmp_path / "tool-versions.toml"),
    )
    return report


def red(report: Report) -> dict[int, list[str]]:
    return {entry.number: entry.notes for entry in report.checks if entry.result == RED}


def test_clean_repository_is_green(
    create_repository: RepositoryFactory,
    sample_base: SampleBase,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    report = full_run(create_repository, sample_base, tmp_path, monkeypatch, None)
    assert red(report) == {}, f"czerwone kontrole czystego repozytorium: {red(report)}"
    green = {entry.number for entry in report.checks if entry.result == GREEN}
    assert green == CHECKS_RUN_IN_SAMPLE
    assert report.green


@pytest.mark.parametrize("name", list(CASES))
def test_error_ends_gate_with_proper_check(
    name: str,
    create_repository: RepositoryFactory,
    sample_base: SampleBase,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    change, check, companion = CASES[name]
    report = full_run(create_repository, sample_base, tmp_path, monkeypatch, change)
    numbers = set(red(report))
    assert not report.green
    assert check in numbers, f"kontrola {check} nie zatrzymała błędu `{name}`: {numbers}"
    assert numbers <= {check} | companion, f"obce czerwone kontrole: {sorted(numbers)}"


def test_nexus_platform_has_one_free_list_file() -> None:
    files = subprocess.run(
        ["git", "ls-files"], cwd=ROOT.parents[1], check=True, capture_output=True, text=True
    ).stdout.splitlines()
    assert sum(1 for file in files if file.endswith("free-without-ai.json")) == 1
    assert not [file for file in files if "forbidden-free-deps" in file]

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
