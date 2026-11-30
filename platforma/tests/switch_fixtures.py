# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
"""Rejestr wydań, zamki i atrapy poleceń do testów `services switch` i `services migrate`."""

from __future__ import annotations

import hashlib
import json
import os
import stat
import subprocess
from collections.abc import Sequence
from dataclasses import dataclass, field
from pathlib import Path

from nexus_releases.version import zapisz_manifest

from services.component_units import Systemd
from services.environments import ServicePaths
from services.install import Deployment

OLD = "20261118-142233-9c0d11aa"
NEW = "20261119-180210-a81d77b0"
THIRD = "20261120-101010-0badc0de"
COMPONENT = "chat"


@dataclass
class FakeCommands:
    """Zapisuje polecenia i zwraca kody ustawione według pierwszego słowa polecenia."""

    calls: list[list[str]] = field(default_factory=list)
    codes: dict[str, int] = field(default_factory=dict)

    def __call__(self, command: Sequence[str]) -> subprocess.CompletedProcess[str]:
        self.calls.append(list(command))
        name = Path(command[0]).name
        return subprocess.CompletedProcess(list(command), self.codes.get(name, 0), "", "błąd")

    def named(self, name: str) -> list[list[str]]:
        return [call for call in self.calls if Path(call[0]).name == name]


def make_paths(root: Path) -> ServicePaths:
    paths = ServicePaths(root / "environments", root / "releases", root / "locks")
    paths.signing_key().parent.mkdir(parents=True)
    paths.signing_key().write_text("klucz", encoding="utf-8")
    paths.events_log().parent.mkdir(parents=True)
    paths.events_log().write_text("", encoding="utf-8")
    return paths


def _seal(directory: Path) -> None:
    for folder, names, files in os.walk(directory, topdown=False):
        for name in [*names, *files]:
            entry = Path(folder, name)
            entry.chmod(stat.S_IMODE(entry.stat().st_mode) & ~0o222)
    directory.chmod(stat.S_IMODE(directory.stat().st_mode) & ~0o222)


def unseal(directory: Path) -> None:
    for folder, names, files in os.walk(directory):
        for name in [*names, *files]:
            Path(folder, name).chmod(0o755)
    directory.chmod(0o755)


def add_release(paths: ServicePaths, version: str, code_id: str = COMPONENT) -> Path:
    """Wydanie z plikami, manifestem sum, manifestem wydania i plikiem podpisu, bez prawa zapisu."""
    release = paths.release_versions(code_id) / version
    files = release / "files"
    files.mkdir(parents=True)
    (files / "run.sh").write_text(f"wersja {version}\n", encoding="utf-8")
    sums = zapisz_manifest(files, release / "MANIFEST.sha256")
    (release / "manifest.json").write_text(
        json.dumps({"files_manifest_sha256": sums, "commit": version[-8:]}), encoding="utf-8"
    )
    (release / "manifest.json.bundle").write_text("{}", encoding="utf-8")
    _seal(release)
    return release


def add_lock(paths: ServicePaths, ecosystem_version: str, components: dict[str, str]) -> Path:
    """Zamek ekosystemu z podpisem, jak w `releases/ecosystem/<wersja>/`."""
    directory = paths.ecosystem_versions() / ecosystem_version
    directory.mkdir(parents=True)
    body = {
        "components": {
            code_id: {"version": version, "start_order": order}
            for order, (code_id, version) in enumerate(components.items())
        }
    }
    lock = directory / "components.lock.json"
    lock.write_text(json.dumps(body), encoding="utf-8")
    (directory / "components.lock.json.bundle").write_text("{}", encoding="utf-8")
    _seal(directory)
    return lock


def accept(paths: ServicePaths, version: str, code_id: str = COMPONENT) -> None:
    event = {
        "type": "platform.release.accepted",
        "data": {"component": code_id, "version": version},
    }
    with paths.events_log().open("a", encoding="utf-8") as log:
        log.write(json.dumps(event) + "\n")


def set_staging_channel(paths: ServicePaths, version: str, code_id: str = COMPONENT) -> None:
    channels = paths.releases / "apps" / code_id / "channels"
    channels.mkdir(parents=True, exist_ok=True)
    link = channels / "staging"
    link.unlink(missing_ok=True)
    link.symlink_to(paths.release_versions(code_id) / version)


def make_deployment(
    root: Path, commands: FakeCommands, registry: list[dict] | None = None
) -> Deployment:
    paths = make_paths(root)
    systemd = Systemd(root / "systemd", commands, root / "run")
    deployment = Deployment(
        paths=paths, run=commands, systemd=systemd, trusted_uid=os.getuid(), report=lambda _: None
    )
    if registry is not None:
        deployment.registry = registry
    return deployment


def sha256_of(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()
