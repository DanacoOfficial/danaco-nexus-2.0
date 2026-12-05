# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           tools/release-pipeline/src/nexus_releases/intake_checks.py
# Responsibility:   Implements intake_checks.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Kontrole przesyłki przy przyjęciu (platform.md, rozdziały „Format artefaktu” oraz „Rejestr produkcji wewnętrznej, kanały i środowiska”): każda niezgodność to odmowa z powodem."""

from __future__ import annotations

import json
import shutil
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from . import submission
from .artifact_files import npm_integrity
from .artifact_manifest import REPOSITORY_ROOT
from .errors import ReleaseError
from .gate.locks import LOCKFILE_NAMES
from .gate.published import PublishedRow, key, load_published
from .gate.run import run_command
from .manifest import validate_manifest
from .repository.registry import RepositoryEntry
from .storage import component_store
from .version import file_checksum

MAIN_REF = "refs/heads/main"
DEFAULT_MIN_FREE_BYTES = 20 * 1024**3
MAX_ARTIFACT_BYTES = 2 * 1024**3


class Rejected(ReleaseError):
    """Przesyłka odrzucona; `reason` trafia do zdarzenia `platform.release.rejected`."""

    def __init__(self, reason: str) -> None:
        super().__init__(reason)
        self.reason = reason


@dataclass(frozen=True)
class CheckSettings:
    registry: dict[str, RepositoryEntry]
    sources: Path
    releases: Path
    published: Path | None = None
    min_free_bytes: int = DEFAULT_MIN_FREE_BYTES


def read_manifest(directory: Path) -> dict[str, Any]:
    try:
        manifest = json.loads((directory / submission.MANIFEST_FILE).read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        raise Rejected(f"manifest.json nie jest odczytywalny: {error}") from error
    try:
        validate_manifest(manifest)
    except ReleaseError as error:
        raise Rejected(str(error)) from error
    return manifest


def _require(condition: bool, reason: str) -> None:
    if not condition:
        raise Rejected(reason)


def check_identity(manifest: dict[str, Any], directory: Path, settings: CheckSettings) -> None:
    entry = settings.registry.get(manifest["component"])
    if entry is None:
        raise Rejected(f"składnik {manifest['component']} spoza rejestru repozytoriów")
    _require(entry.releasable, f"{manifest['component']} jest częścią aplikacji {entry.repository}")
    _require(
        manifest["repository"] == f"{REPOSITORY_ROOT}/{entry.repository}",
        f"repozytorium {manifest['repository']} różni się od rejestru ({entry.repository})",
    )
    _require(manifest["layer"] == entry.layer, f"warstwa {manifest['layer']} różni się od rejestru")
    _require(
        manifest["kinds"] and set(manifest["kinds"]) <= set(entry.kinds),
        f"rodzaje {manifest['kinds']} spoza rejestru {list(entry.kinds)}",
    )
    _require(
        manifest["commit"].startswith(manifest["version"].rsplit("-", 1)[1]),
        "wersja nie kończy się skrótem commita",
    )
    expected = submission.submission_name(entry.repository, manifest["version"])
    _require(directory.name == expected, f"nazwa katalogu {directory.name} zamiast {expected}")


def check_source(manifest: dict[str, Any], settings: CheckSettings) -> None:
    source = manifest["source"]
    _require(not source["preview"], "przesyłka pochodzi z budowy lokalnej (preview: true)")
    _require(source["ref"] == MAIN_REF, f"gałąź {source['ref']} zamiast {MAIN_REF}")
    _require(source["pull_request"] is None, "aplikacje nie mają PR (repozytorium wewnętrzne)")
    _require(
        on_main(settings.sources, manifest["repository"], manifest["commit"]),
        "commit nie należy do main repozytorium wewnętrznego aplikacji",
    )


def on_main(sources: Path, repository: str, commit: str) -> bool:
    """Commit jest na `main` w repozytorium `<sources>/<element>` (kod aplikacji)."""
    code = sources / repository.removeprefix(f"{REPOSITORY_ROOT}/")
    if not code.is_dir():
        return False
    result = run_command(
        ["git", "-c", "safe.directory=*", "merge-base", "--is-ancestor", commit, "main"],
        code,
        limit_s=60,
    )
    return result.ok


def check_gate(manifest: dict[str, Any], directory: Path) -> None:
    report_file = directory / submission.REPORT_FILE
    _require(
        file_checksum(report_file) == manifest["gate"]["report_sha256"],
        "suma raportu kontroli jakości różni się od manifestu",
    )
    report = json.loads(report_file.read_text(encoding="utf-8"))
    _require(report.get("result") == "green", "raport kontroli jakości nie jest zielony")
    _require(
        report.get("event") == "push" and not report.get("preview"),
        "raport kontroli jakości spoza `push`",
    )
    _require(
        report.get("commit") == manifest["commit"], "raport kontroli jakości dotyczy innego commita"
    )
    tests = manifest["gate"]["tests"]
    _require(tests["full_run"] is True, "kontrola jakości nie wykonała pełnego przebiegu testów")
    _require(tests["failed"] == 0, "kontrola jakości ma niezaliczone testy")
    _require(
        tests["executed"] == tests["collected"] - tests["deselected"],
        f"gate.tests.executed ({tests['executed']}) różni się od zebranych minus odznaczone "
        f"({tests['collected'] - tests['deselected']})",
    )
    gate = manifest["gate"]
    _require(
        gate["osv"]["findings"] == 0 and gate["gitleaks"]["findings"] == 0,
        "kontrola jakości ma ustalenia",
    )
    _require(
        gate["trivy"]["high"] == 0 and gate["trivy"]["critical"] == 0, "skan artefaktu ma ustalenia"
    )


def check_files(manifest: dict[str, Any], directory: Path, settings: CheckSettings) -> None:
    archive = directory / manifest["artifact"]["file"]
    _require(archive.name == submission.ARTIFACT_FILE and archive.is_file(), "brak artefaktu")
    _require(archive.stat().st_size == manifest["artifact"]["size"], "rozmiar artefaktu różni się")
    _require(archive.stat().st_size <= MAX_ARTIFACT_BYTES, "artefakt przekracza limit 2 GB")
    _require(file_checksum(archive) == manifest["artifact"]["sha256"], "suma artefaktu różni się")
    sbom = directory / manifest["sbom"]["file"]
    _require(
        sbom.is_file() and file_checksum(sbom) == manifest["sbom"]["sha256"], "suma SBOM różni się"
    )
    free = shutil.disk_usage(settings.releases).free
    _require(free >= settings.min_free_bytes, f"wolne miejsce {free} B poniżej progu")


def _package_matches(package: dict[str, Any], file: Path) -> bool:
    if package["ecosystem"] == "python":
        return package["sha256"] == file_checksum(file)
    return package["integrity"] == npm_integrity(file)


def check_packages(manifest: dict[str, Any], directory: Path) -> None:
    _require(
        not manifest["packages"] or "package" in manifest["kinds"],
        "pakiety w składniku bez rodzaju package",
    )
    for package in manifest["packages"]:
        file = directory / package["file"]
        _require(
            file.parent == directory / submission.PACKAGES_DIRECTORY and file.is_file(),
            f"brak pliku pakietu {package['file']}",
        )
        _require(_package_matches(package, file), f"suma pakietu {package['name']} różni się")


def _published_row(rows: dict[Any, PublishedRow], package: dict[str, Any]) -> PublishedRow | None:
    return rows.get(key(package["ecosystem"], package["name"], package["version"]))


def check_consumed(manifest: dict[str, Any], settings: CheckSettings) -> None:
    if not manifest["consumes"]:
        return
    published = settings.published
    if published is None or not published.is_file():
        raise Rejected("brak wykazu wydanych pakietów")
    rows = load_published(published)
    for package in manifest["consumes"]:
        row = _published_row(rows, package)
        label = f"{package['name']} {package['version']}"
        if row is None or row.withdrawn:
            raise Rejected(f"pakiet {label} nie jest wydany")
        _require(
            (row.sha256, row.integrity) == (package["sha256"], package["integrity"]),
            f"suma pakietu {label} różni się od wykazu wydanych",
        )


def check_migrations_and_registry(manifest: dict[str, Any], settings: CheckSettings) -> None:
    floor = manifest["rollback_floor"]
    contract = any(item["phase"] == "contract" for item in manifest["migrations"])
    _require(floor is not None or not contract, "migracja contract wymaga rollback_floor")
    store = component_store(settings.releases, manifest["component"], settings.releases)
    _require(
        floor is None or (store.wersje / floor).is_dir(),
        f"rollback_floor {floor} nie istnieje w rejestrze",
    )
    _require(
        not (store.wersje / manifest["version"]).exists(),
        f"wersja {manifest['version']} już istnieje; wersje są niezmienne",
    )
    files = manifest["registry_files"]
    premium = manifest["layer"] == "premium"
    _require(not (premium and files["extension_points"]), "warstwa premium nie ma extension_points")
    _require(premium or not files["extensions"], "extensions tylko w warstwie premium")


def check_submission(directory: Path, settings: CheckSettings) -> dict[str, Any]:
    """Wszystkie kontrole przesyłki; zwraca zwalidowany manifest albo rzuca `Rejected`."""
    try:
        submission.verify_sums(directory)
    except ReleaseError as error:
        raise Rejected(str(error)) from error
    manifest = read_manifest(directory)
    check_identity(manifest, directory, settings)
    check_source(manifest, settings)
    check_gate(manifest, directory)
    check_files(manifest, directory, settings)
    check_packages(manifest, directory)
    check_consumed(manifest, settings)
    check_migrations_and_registry(manifest, settings)
    return manifest


def count_archive_locks(files: Path) -> int:
    locks = files / "locks"
    if not locks.is_dir():
        return 0
    return sum(1 for file in locks.rglob("*") if file.is_file() and file.name in LOCKFILE_NAMES)

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
