# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           tools/release-pipeline/tests/release/test_intake.py
# Responsibility:   Implements test_intake.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""`accept`: odmowy z powodem i przyjęcie poprawnego artefaktu do rejestru wydań."""

from __future__ import annotations

import json
import subprocess
from collections.abc import Callable
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import pytest

from nexus_releases.intake import accept_all, accept_one, describe

from .conftest import Environment, rewrite_submission
from .helpers import git

Mutation = Callable[[dict[str, Any]], None]


def _reject(environment: Environment, mutate: Mutation, fragment: str) -> None:
    directory = environment.build()
    rewrite_submission(directory, mutate)
    result = accept_one(directory, environment.settings)
    assert not result.accepted
    assert fragment in (result.reason or "")
    event = environment.events()[-1]
    assert event["type"] == "platform.release.rejected"
    assert event["data"]["reason"] == result.reason
    assert not directory.exists()
    assert not (environment.releases / "apps" / "chat" / "versions").exists() or not list(
        (environment.releases / "apps" / "chat" / "versions").glob("*[!.tmp]")
    )


def _set(path: str, value: Any) -> Mutation:
    def mutate(manifest: dict[str, Any]) -> None:
        target = manifest
        *parents, last = path.split(".")
        for name in parents:
            target = target[name]
        target[last] = value

    return mutate


def test_commit_outside_main_of_application_is_rejected(environment: Environment) -> None:
    environment.commit({"x.py": "x = 1\n"})
    directory = environment.build()
    git(environment.repository, "reset", "-q", "--hard", "HEAD~1")
    result = accept_one(directory, environment.settings)
    assert not result.accepted
    assert "main repozytorium wewnętrznego" in (result.reason or "")
    assert environment.events()[-1]["type"] == "platform.release.rejected"


def test_manifest_with_pull_request_is_rejected(environment: Environment) -> None:
    _reject(environment, _set("source.pull_request", 41), "nie mają PR")


def test_preview_manifest_is_rejected(environment: Environment) -> None:
    _reject(environment, _set("source.preview", True), "preview: true")


def test_unknown_manifest_fields_are_rejected(environment: Environment) -> None:
    for mutate, fragment in (
        (_set("caddy_fragment", "x"), "caddy_fragment"),
        (_set("smoke.ready", "/health/ready"), "smoke.ready"),
        (_set("smoke.public_probes", []), "smoke.public_probes"),
    ):
        environment.build(moment=datetime(2026, 11, 18, 14, 22, 33, tzinfo=UTC))
        directory = next((environment.incoming / "ready").iterdir())
        rewrite_submission(directory, mutate)
        result = accept_one(directory, environment.settings)
        assert not result.accepted and fragment in (result.reason or "")


def test_changed_archive_byte_is_rejected(environment: Environment) -> None:
    directory = environment.build()
    archive = directory / "artifact.tar.zst"
    data = bytearray(archive.read_bytes())
    data[len(data) // 2] ^= 0xFF
    archive.write_bytes(bytes(data))
    result = accept_one(directory, environment.settings)
    assert not result.accepted
    assert "SHA256SUMS" in (result.reason or "")


def test_archive_with_recomputed_sums_still_fails_manifest_checksum(
    environment: Environment,
) -> None:
    directory = environment.build()
    archive = directory / "artifact.tar.zst"
    archive.write_bytes(archive.read_bytes() + b"\0")
    rewrite_submission(directory, lambda manifest: None)
    result = accept_one(directory, environment.settings)
    assert "rozmiar artefaktu" in (result.reason or "")


def test_test_count_mismatch_is_rejected(environment: Environment) -> None:
    _reject(environment, _set("gate.tests.executed", 9), "gate.tests.executed")


def test_partial_test_run_is_rejected(environment: Environment) -> None:
    _reject(environment, _set("gate.tests.full_run", False), "pełnego przebiegu")


def test_unknown_component_is_rejected(environment: Environment) -> None:
    _reject(environment, _set("component", "robot"), "spoza rejestru")


def test_manifest_files_sum_mismatch_is_rejected(environment: Environment) -> None:
    _reject(environment, _set("files_manifest_sha256", "b" * 64), "files_manifest_sha256")


def test_contract_migration_requires_rollback_floor(environment: Environment) -> None:
    migration = {"database": "d", "id": "0001", "phase": "contract", "sha256": "c" * 64}
    _reject(environment, _set("migrations", [migration]), "rollback_floor")


def test_unreleased_consumed_package_is_rejected(environment: Environment) -> None:
    consumed = {
        "ecosystem": "python",
        "name": "nexus-x",
        "version": "1.0.0",
        "sha256": "d" * 64,
        "integrity": None,
    }
    _reject(environment, _set("consumes", [consumed]), "brak wykazu wydanych pakietów")


def test_valid_artifact_lands_in_registry(environment: Environment) -> None:
    directory = environment.build()
    manifest = json.loads((directory / "manifest.json").read_text())
    result = accept_one(directory, environment.settings)
    assert result.accepted and result.version == manifest["version"]
    version = environment.releases / "apps" / "chat" / "versions" / manifest["version"]
    assert (version / "files" / "app.py").read_text() == "print('chat')\n"
    for name in (
        "manifest.json",
        "manifest.json.bundle",
        "sbom.cdx.json",
        "gate-report.json",
        "MANIFEST.sha256",
        "SHA256SUMS",
    ):
        assert (version / name).is_file()
    verify = subprocess.run(
        [
            "cosign",
            "verify-blob",
            "--key",
            str(environment.settings.public_key),
            "--bundle",
            str(version / "manifest.json.bundle"),
            "--insecure-ignore-tlog",
            str(version / "manifest.json"),
        ],
        capture_output=True,
        check=False,
    )
    assert verify.returncode == 0
    sums = subprocess.run(
        ["sha256sum", "-c", "../MANIFEST.sha256"],
        cwd=version / "files",
        capture_output=True,
        check=False,
    )
    assert sums.returncode == 0
    writable = subprocess.run(
        ["find", str(version), "-perm", "/222"], capture_output=True, text=True, check=True
    )
    assert writable.stdout == ""
    assert not directory.exists()
    assert (environment.releases / "apps" / "chat" / "channels").is_dir()
    events = environment.events()
    assert [event["type"] for event in events] == ["platform.release.accepted"]
    assert events[0]["data"]["artifact_sha256"] == manifest["artifact"]["sha256"]
    operations = (environment.releases / "log" / "operations.jsonl").read_text().splitlines()
    assert json.loads(operations[-1])["operation"] == "accept"


def test_unchanged_file_is_hard_linked_to_previous_version(environment: Environment) -> None:
    first = environment.build()
    first_version = json.loads((first / "manifest.json").read_text())["version"]
    accept_one(first, environment.settings)
    environment.commit({"nowy.txt": "nowy plik\n"})
    second = environment.build(moment=datetime(2026, 11, 19, 8, 0, 0, tzinfo=UTC))
    second_version = json.loads((second / "manifest.json").read_text())["version"]
    accept_one(second, environment.settings)
    base = environment.releases / "apps" / "chat" / "versions"
    app = base / second_version / "files" / "app.py"
    assert app.stat().st_nlink >= 2
    assert app.stat().st_ino == (base / first_version / "files" / "app.py").stat().st_ino
    assert (base / second_version / "files" / "nowy.txt").stat().st_nlink == 1


def test_same_version_is_never_accepted_twice(environment: Environment) -> None:
    directory = environment.build()
    accept_one(directory, environment.settings)
    environment.build()
    result = accept_one(next((environment.incoming / "ready").iterdir()), environment.settings)
    assert not result.accepted and "już istnieje" in (result.reason or "")


def test_accept_all_processes_each_submission_and_describes_them(environment: Environment) -> None:
    environment.build()
    results = accept_all(environment.incoming, environment.settings)
    assert [r.accepted for r in results] == [True]
    assert "przyjęta" in describe(results)
    assert accept_all(environment.incoming, environment.settings) == []


def test_failure_in_sealing_cleans_temporary_directory(environment: Environment) -> None:
    def failing_sealer(component: str | None, version: str) -> None:
        raise RuntimeError("awaria nakładki")

    environment.settings.sealer = failing_sealer
    directory = environment.build()
    with pytest.raises(RuntimeError, match="awaria"):
        accept_one(directory, environment.settings)
    versions = environment.releases / "apps" / "chat" / "versions"
    assert list(versions.iterdir()) == []
    assert directory.exists()


def test_corrupt_archive_is_rejected_with_reason(environment: Environment, tmp_path: Path) -> None:
    directory = environment.build()
    (directory / "artifact.tar.zst").write_bytes(b"to nie jest zstd")
    manifest = json.loads((directory / "manifest.json").read_text())

    def mutate(data: dict[str, Any]) -> None:
        import hashlib

        content = b"to nie jest zstd"
        data["artifact"]["sha256"] = hashlib.sha256(content).hexdigest()
        data["artifact"]["size"] = len(content)

    rewrite_submission(directory, mutate)
    result = accept_one(directory, environment.settings)
    assert not result.accepted
    assert manifest["version"]
    assert "rozpakować" in (result.reason or "") or "zstd" in (result.reason or "")

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
