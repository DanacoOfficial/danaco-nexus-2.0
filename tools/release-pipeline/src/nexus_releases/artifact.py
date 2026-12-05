# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           tools/release-pipeline/src/nexus_releases/artifact.py
# Responsibility:   Implements artifact.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""`nexus-releases artifact build`: przesyłka z artefaktem aplikacji, manifestem i dowodami kontroli jakości.

Artefakt obejmuje całą aplikację z `<element>/kod` (rozstrzygnięcie „Wydanie całej aplikacji”); części aplikacji trafiają
do podkatalogów artefaktu, a ich raporty kontroli jakości składają się w jeden raport aplikacji.
"""

from __future__ import annotations

import json
import os
import shutil
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

from . import submission
from .application import GATE_REPORT, Application, combine_reports, load_application
from .archive import pack
from .artifact_files import (
    SBOM_FILE,
    collect,
    consumed_packages,
    generate_sbom,
    git_output,
    write_requirements,
)
from .artifact_manifest import build_manifest, gate_section, require_gate
from .artifact_packages import PACKAGES_DIRECTORY, build_packages
from .errors import ReleaseError
from .manifest import new_version, validate_manifest
from .repository.registry import DEFAULT_REGISTRY, RepositoryEntry, load_registry
from .version import file_checksum, write_manifest

MAX_ARTIFACT_BYTES = 2 * 1024**3
FILES_MANIFEST = "MANIFEST.sha256"

SbomWriter = Callable[[Path, Path], int]


@dataclass(frozen=True)
class BuildRequest:
    directory: Path
    report: Path | None
    incoming: Path
    published: Path | None = None
    registry_file: Path = DEFAULT_REGISTRY
    moment: datetime | None = None
    sbom_writer: SbomWriter = generate_sbom


def _require_clean(directory: Path) -> None:
    if git_output(directory, "status", "--porcelain"):
        raise ReleaseError(
            "Drzewo robocze nie jest czyste; artefakt powstaje z zatwierdzonego commita."
        )


def _check_registry(release: dict, registry_file: Path) -> RepositoryEntry:
    entry = load_registry(registry_file, with_trial=True).get(release["id"])
    if entry is None:
        raise ReleaseError(f"Składnik {release['id']} nie ma wpisu w rejestrze repozytoriów.")
    if not entry.releasable:
        raise ReleaseError(
            f"{release['id']} jest częścią aplikacji {entry.repository}; wydaje się całą aplikację."
        )
    if entry.layer != release["layer"]:
        raise ReleaseError(f"Warstwa {release['layer']} różni się od rejestru ({entry.layer}).")
    return entry


def _require_main(directory: Path, commit: str) -> None:
    """Wersja powstaje z `main` repozytorium wewnętrznego aplikacji (bez zdalnego i bez PR)."""
    if git_output(directory, "rev-parse", "main") != commit:
        raise ReleaseError("Artefakt powstaje z gałęzi main repozytorium wewnętrznego aplikacji.")


def _reports(request: BuildRequest, application: Application) -> list[dict]:
    if request.report is not None:
        return [json.loads(request.report.read_text(encoding="utf-8"))]
    files = [part.directory / GATE_REPORT for part in application.parts]
    missing = [str(file) for file in files if not file.is_file()]
    if missing:
        raise ReleaseError("Brak raportu kontroli jakości części: " + ", ".join(missing))
    return [json.loads(file.read_text(encoding="utf-8")) for file in files]


def _stage(application: Application, work: Path) -> tuple[Path, int]:
    stage = work / "tree"
    stage.mkdir()
    lock_count = 0
    for part in application.parts:
        target = stage / part.name if part.name else stage
        target.mkdir(exist_ok=True)
        lock_count += collect(part.directory, part.release, target)
        if (
            "service" in part.release.get("kinds", [])
            and (part.directory / ".python-version").is_file()
        ):
            write_requirements(part.directory, target)
    return stage, lock_count


def _runtime_directory(application: Application) -> Path:
    for part in application.parts:
        if (part.directory / ".python-version").is_file():
            return part.directory
    return application.directory


def _packages(application: Application, target: Path) -> list[dict]:
    built = []
    for part in application.parts:
        if part.release.get("packages"):
            built += build_packages(part.directory, part.release["packages"], target)
    return built


def _consumed(application: Application, published: Path | None) -> list[dict]:
    seen: dict[str, dict] = {}
    for part in application.parts:
        for package in consumed_packages(part.directory, published):
            seen[json.dumps(package, sort_keys=True)] = package
    return list(seen.values())


def _check_locks(results: dict, lock_count: int) -> None:
    reported = results[5]["counts"].get("locks", 0)
    if reported != lock_count:
        raise ReleaseError(
            f"Kontrola jakości przeskanowała {reported} blokad, a artefakt zawiera {lock_count}."
        )


def build_artifact(request: BuildRequest) -> Path:
    """Zwraca katalog przesyłki w `ready/`; każdy błąd przed `rename` zostawia skrzynkę nietkniętą."""
    application = load_application(request.directory)
    directory = application.directory
    release = application.release
    _require_clean(directory)
    entry = _check_registry(release, request.registry_file)
    commit = git_output(directory, "rev-parse", "HEAD")
    _require_main(directory, commit)
    report = combine_reports(_reports(request, application))
    require_gate(report, commit)
    moment = request.moment or datetime.now(UTC)
    version = new_version(commit, moment)
    work = (
        request.incoming / submission.WORK / submission.submission_name(entry.repository, version)
    )
    work.mkdir(parents=True)
    try:
        _write_submission(request, application, entry, work, version, commit, moment, report)
    except BaseException:
        shutil.rmtree(work, ignore_errors=True)
        raise
    return submission.deliver(work, request.incoming)


def _write_submission(
    request: BuildRequest,
    application: Application,
    entry: RepositoryEntry,
    work: Path,
    version: str,
    commit: str,
    moment: datetime,
    report: dict,
) -> None:
    directory = application.directory
    results = require_gate(report, commit)
    stage, lock_count = _stage(application, work)
    _check_locks(results, lock_count)
    (work / submission.REPORT_FILE).write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    commit_time = int(git_output(directory, "show", "-s", "--format=%ct", commit))
    archive = work / submission.ARTIFACT_FILE
    pack(stage, archive, commit_time)
    size = archive.stat().st_size
    if size > MAX_ARTIFACT_BYTES:
        raise ReleaseError(f"Artefakt ma {size} bajtów, limit to {MAX_ARTIFACT_BYTES}.")
    components = request.sbom_writer(stage, work / SBOM_FILE)
    files_sum = write_manifest(stage, work / FILES_MANIFEST)
    (work / FILES_MANIFEST).unlink()
    packages = _packages(application, work / PACKAGES_DIRECTORY)
    shutil.rmtree(stage)
    manifest = build_manifest(
        release=application.release,
        repository=entry.repository,
        directory=directory,
        runtime_directory=_runtime_directory(application),
        version=version,
        commit=commit,
        built_at=moment,
        artifact={"file": archive.name, "sha256": file_checksum(archive), "size": size},
        files_manifest_sha256=files_sum,
        sbom={"file": SBOM_FILE, "sha256": file_checksum(work / SBOM_FILE), "components": components},
        gate=gate_section(results, file_checksum(work / submission.REPORT_FILE)),
        packages=packages,
        consumes=_consumed(application, request.published),
    )
    validate_manifest(manifest)
    (work / submission.MANIFEST_FILE).write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    submission.write_sums(work)
    os.sync()

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
