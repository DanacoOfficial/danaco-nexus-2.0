"""`nexus-releases artifact build`: przesyłka z artefaktem, manifestem i dowodami bramki."""

from __future__ import annotations

import json
import os
import shutil
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

from . import submission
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
from .errors import BladWydania
from .gate.config import load_release
from .github import GithubClient, merged_pull_request
from .manifest import new_version, validate_manifest
from .repository.registry import DEFAULT_REGISTRY, load_registry
from .version import suma_pliku, zapisz_manifest

MAX_ARTIFACT_BYTES = 2 * 1024**3
FILES_MANIFEST = "MANIFEST.sha256"

SbomWriter = Callable[[Path, Path], int]


@dataclass(frozen=True)
class BuildRequest:
    directory: Path
    report: Path
    incoming: Path
    github: GithubClient
    published: Path | None = None
    registry_file: Path = DEFAULT_REGISTRY
    moment: datetime | None = None
    sbom_writer: SbomWriter = generate_sbom


def _require_clean(directory: Path) -> None:
    if git_output(directory, "status", "--porcelain"):
        raise BladWydania(
            "Drzewo robocze nie jest czyste; artefakt powstaje z zatwierdzonego commita."
        )


def _check_registry(release: dict, registry_file: Path) -> None:
    entry = load_registry(registry_file, with_trial=True).get(release["id"])
    if entry is None:
        raise BladWydania(f"Składnik {release['id']} nie ma wpisu w rejestrze repozytoriów.")
    if entry.layer != release["layer"]:
        raise BladWydania(f"Warstwa {release['layer']} różni się od rejestru ({entry.layer}).")


def _stage(request: BuildRequest, release: dict, work: Path) -> tuple[Path, int]:
    stage = work / "tree"
    stage.mkdir()
    lock_count = collect(request.directory, release, stage)
    if "service" in release.get("kinds", []) and (request.directory / ".python-version").is_file():
        write_requirements(request.directory, stage)
    return stage, lock_count


def _check_locks(results: dict, lock_count: int) -> None:
    reported = results[5]["counts"].get("locks", 0)
    if reported != lock_count:
        raise BladWydania(
            f"Bramka przeskanowała {reported} blokad, a artefakt zawiera {lock_count}."
        )


def build_artifact(request: BuildRequest) -> Path:
    """Zwraca katalog przesyłki w `ready/`; każdy błąd przed `rename` zostawia skrzynkę nietkniętą."""
    directory = request.directory.resolve()
    release = load_release(directory)
    _require_clean(directory)
    _check_registry(release, request.registry_file)
    commit = git_output(directory, "rev-parse", "HEAD")
    report_text = request.report.read_text(encoding="utf-8")
    results = require_gate(json.loads(report_text), commit)
    moment = request.moment or datetime.now(UTC)
    version = new_version(commit, moment)
    repository = release.get("repository", f"nexus-{release['id']}")
    pull_request = merged_pull_request(request.github, f"DanacoGroup/{repository}", commit)
    work = request.incoming / submission.WORK / submission.submission_name(repository, version)
    work.mkdir(parents=True)
    try:
        _write_submission(request, release, work, version, commit, moment, results, pull_request)
    except BaseException:
        shutil.rmtree(work, ignore_errors=True)
        raise
    return submission.deliver(work, request.incoming)


def _write_submission(
    request: BuildRequest,
    release: dict,
    work: Path,
    version: str,
    commit: str,
    moment: datetime,
    results: dict,
    pull_request: int | None,
) -> None:
    directory = request.directory.resolve()
    stage, lock_count = _stage(request, release, work)
    _check_locks(results, lock_count)
    shutil.copyfile(request.report, work / submission.REPORT_FILE)
    commit_time = int(git_output(directory, "show", "-s", "--format=%ct", commit))
    archive = work / submission.ARTIFACT_FILE
    pack(stage, archive, commit_time)
    size = archive.stat().st_size
    if size > MAX_ARTIFACT_BYTES:
        raise BladWydania(f"Artefakt ma {size} bajtów, limit to {MAX_ARTIFACT_BYTES}.")
    components = request.sbom_writer(stage, work / SBOM_FILE)
    files_sum = zapisz_manifest(stage, work / FILES_MANIFEST)
    (work / FILES_MANIFEST).unlink()
    packages = (
        build_packages(directory, release.get("packages", []), work / PACKAGES_DIRECTORY)
        if release.get("packages")
        else []
    )
    shutil.rmtree(stage)
    manifest = build_manifest(
        release=release,
        directory=directory,
        version=version,
        commit=commit,
        built_at=moment,
        pull_request=pull_request,
        artifact={"file": archive.name, "sha256": suma_pliku(archive), "size": size},
        files_manifest_sha256=files_sum,
        sbom={"file": SBOM_FILE, "sha256": suma_pliku(work / SBOM_FILE), "components": components},
        gate=gate_section(results, suma_pliku(work / submission.REPORT_FILE)),
        packages=packages,
        consumes=consumed_packages(directory, request.published),
    )
    validate_manifest(manifest)
    (work / submission.MANIFEST_FILE).write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    submission.write_sums(work)
    os.sync()
