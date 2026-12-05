# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           tools/release-pipeline/src/nexus_releases/intake.py
# Responsibility:   Implements intake.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""`nexus-releases accept`: przyjęcie przesyłek ze skrzynki `ready/` do rejestru wydań."""

from __future__ import annotations

import shutil
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from . import signing, submission
from .archive import unpack
from .errors import ReleaseError
from .events import ReleaseLog
from .intake_checks import CheckSettings, Rejected, check_submission, count_archive_locks
from .lock import Lock
from .prune import remove_version
from .repository.registry import DEFAULT_REGISTRY, load_registry
from .sealing import Preparer, Sealer, sudo_preparer, sudo_sealer
from .storage import Store, component_store
from .venv import build_venv
from .version import MANIFEST_NAME, file_checksum, write_manifest

INTAKE_LOCK = "intake.lock"
META_FILES = (
    submission.MANIFEST_FILE,
    signing.BUNDLE_FILE,
    submission.SBOM_FILE,
    submission.REPORT_FILE,
    MANIFEST_NAME,
)


@dataclass
class IntakeSettings:
    releases: Path
    locks: Path
    key: Path
    password_file: Path
    public_key: Path
    checks: CheckSettings
    log: ReleaseLog
    sealer: Sealer = sudo_sealer
    preparer: Preparer = sudo_preparer
    discard: Callable[[Path], None] = remove_version
    venv_builder: Callable[[Path, str], None] = build_venv
    lock_wait_s: float = 900.0


@dataclass(frozen=True)
class IntakeResult:
    name: str
    accepted: bool
    component: str | None = None
    version: str | None = None
    reason: str | None = None


def default_checks(releases: Path, sources: Path, published: Path | None) -> CheckSettings:
    return CheckSettings(
        registry=load_registry(DEFAULT_REGISTRY, with_trial=True),
        sources=sources,
        releases=releases,
        published=published,
    )


def _store(settings: IntakeSettings, component: str) -> Store:
    return component_store(settings.releases, component, settings.locks)


def _extract(
    directory: Path, manifest: dict[str, Any], files: Path, settings: IntakeSettings
) -> None:
    try:
        unpack(directory / manifest["artifact"]["file"], files)
    except ReleaseError as error:
        raise Rejected(str(error)) from error
    expected = manifest["files_manifest_sha256"]
    actual = write_manifest(files, files.parent / MANIFEST_NAME)
    if actual != expected:
        raise Rejected("suma listy plików po rozpakowaniu różni się od files_manifest_sha256")
    locks = count_archive_locks(files)
    if locks != manifest["gate"]["osv"]["lockfiles"]:
        raise Rejected(
            f"archiwum ma {locks} blokad, a kontrola jakości przeskanowała "
            f"{manifest['gate']['osv']['lockfiles']}"
        )
    python = manifest["runtime"]["python"]
    if python is None:
        return
    # Aplikacja z częściami ma tę cechę, że każda część z usługą Pythona ma własny `.venv`.
    # (rozstrzygnięcie „Wydanie całej aplikacji”)
    for place in (files, *sorted(d for d in files.iterdir() if d.is_dir())):
        if (place / "requirements.lock").is_file():
            settings.venv_builder(place, python)


def _write_metadata(directory: Path, target: Path, settings: IntakeSettings) -> None:
    for name in (submission.MANIFEST_FILE, submission.SBOM_FILE, submission.REPORT_FILE):
        shutil.copyfile(directory / name, target / name)
    signing.sign(target / submission.MANIFEST_FILE, settings.key, settings.password_file)
    signing.verify(target / submission.MANIFEST_FILE, settings.public_key)
    lines = [f"{file_checksum(target / name)}  {name}\n" for name in sorted(META_FILES)]
    (target / submission.SUMS_FILE).write_text("".join(lines), encoding="utf-8")


def _install(directory: Path, manifest: dict[str, Any], settings: IntakeSettings) -> None:
    component, version = manifest["component"], manifest["version"]
    store = _store(settings, component)
    if not store.wersje.is_dir():
        settings.preparer(component)
    temporary = store.wersje / f"{version}.tmp"
    if temporary.exists():
        settings.discard(temporary)
    try:
        _extract(directory, manifest, temporary / "files", settings)
        _write_metadata(directory, temporary, settings)
        settings.sealer(component, version)
    except BaseException:
        if temporary.exists():
            settings.discard(temporary)
        raise


def _accepted_data(manifest: dict[str, Any]) -> dict[str, Any]:
    return {
        "component": manifest["component"],
        "version": manifest["version"],
        "commit": manifest["commit"],
        "pull_request": manifest["source"]["pull_request"],
        "artifact_sha256": manifest["artifact"]["sha256"],
    }


def accept_one(directory: Path, settings: IntakeSettings) -> IntakeResult:
    """Przyjmuje jedną przesyłkę; odmowa to wynik z powodem, błąd infrastruktury to wyjątek."""
    manifest: dict[str, Any] | None = None
    try:
        manifest = check_submission(directory, settings.checks)
        _install(directory, manifest, settings)
    except Rejected as rejection:
        return _reject(directory, manifest, rejection.reason, settings)
    settings.log.event("platform.release.accepted", _accepted_data(manifest))
    settings.log.operation(
        "accept", component=manifest["component"], version=manifest["version"], run=directory.name
    )
    settings.discard(directory)
    return IntakeResult(directory.name, True, manifest["component"], manifest["version"])


def _reject(
    directory: Path, manifest: dict[str, Any] | None, reason: str, settings: IntakeSettings
) -> IntakeResult:
    component = manifest["component"] if manifest else directory.name.split("--")[0]
    settings.log.event(
        "platform.release.rejected",
        {"component": component, "run_id": directory.name, "reason": reason},
    )
    settings.log.operation("reject", component=component, run=directory.name, reason=reason)
    settings.discard(directory)
    return IntakeResult(directory.name, False, component, None, reason)


def pending(incoming: Path) -> list[Path]:
    ready = incoming / submission.READY
    return sorted(entry for entry in ready.iterdir() if entry.is_dir()) if ready.is_dir() else []


def accept_all(incoming: Path, settings: IntakeSettings) -> list[IntakeResult]:
    """Wszystkie kompletne przesyłki, pojedynczo; jedna blokada chroni przed drugim przebiegiem."""
    lock = Lock(settings.locks / INTAKE_LOCK, settings.lock_wait_s)
    results = []
    with lock:
        for directory in pending(incoming):
            results.append(accept_one(directory, settings))
    return results


def describe(results: list[IntakeResult]) -> str:
    lines = [
        f"{'przyjęta' if r.accepted else 'ODRZUCONA'}  {r.name}"
        + (f"  {r.version}" if r.accepted else f"  {r.reason}")
        for r in results
    ]
    return "\n".join(lines)

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
