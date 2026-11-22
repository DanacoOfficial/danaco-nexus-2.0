# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
"""Kontrole przed przestawieniem środowiska: niezmienność wydania, podpis, zamek ekosystemu, przedsionek."""

from __future__ import annotations

import json
import os
import shutil
import stat
import subprocess
from collections.abc import Callable, Sequence
from pathlib import Path

from nexus_releases.errors import BladIntegralnosci
from nexus_releases.storage import poprawna_wersja
from nexus_releases.version import NAZWA_MANIFESTU, weryfikuj_manifest

from .environments import ServicePaths
from .errors import SwitchError

RELEASE_MANIFEST = "manifest.json"
FILES_SUM_FIELD = "files_manifest_sha256"
COSIGN_FALLBACK = Path("/danaco-nexus/danaco-programs/bin/cosign")
SIGNATURE_TIMEOUT_S = 60
_WRITE_BITS = stat.S_IWUSR | stat.S_IWGRP | stat.S_IWOTH

Runner = Callable[[Sequence[str]], "subprocess.CompletedProcess[str]"]


def run_command(command: Sequence[str]) -> subprocess.CompletedProcess[str]:
    """Uruchamia polecenie bez powłoki; kod wyjścia i wyjście sprawdza wywołujący."""
    return subprocess.run(  # noqa: S603
        list(command),
        capture_output=True,
        text=True,
        check=False,
        timeout=SIGNATURE_TIMEOUT_S,
    )


def find_cosign() -> str:
    return shutil.which("cosign") or str(COSIGN_FALLBACK)


def assert_immutable(root: Path, trusted_uid: int) -> None:
    """Drzewo wydania należy do zaufanego konta i nie ma żadnego prawa zapisu."""
    entries = [root]
    for directory, names, files in os.walk(root):
        entries += [Path(directory, name) for name in (*names, *files)]
    for entry in entries:
        state = entry.lstat()
        if stat.S_ISLNK(state.st_mode):
            continue
        if state.st_uid != trusted_uid:
            raise SwitchError(f"{entry}: właścicielem wydania musi być konto o UID {trusted_uid}")
        if state.st_mode & _WRITE_BITS:
            raise SwitchError(f"{entry}: wydanie ma prawo zapisu, a jest niezmienne")


def verify_signature(paths: ServicePaths, signed_file: Path, run: Runner = run_command) -> None:
    """`cosign verify-blob` kluczem rejestru; plik podpisu leży obok pliku jako `<plik>.bundle`."""
    bundle = signed_file.with_name(signed_file.name + ".bundle")
    for required in (paths.signing_key(), bundle, signed_file):
        if not required.is_file():
            raise SwitchError(f"brak {required}")
    result = run(
        [
            find_cosign(),
            "verify-blob",
            "--key",
            str(paths.signing_key()),
            "--bundle",
            str(bundle),
            "--insecure-ignore-tlog=true",
            str(signed_file),
        ]
    )
    if result.returncode != 0:
        raise SwitchError(f"podpis {signed_file.name} niezgodny z kluczem rejestru")


def _signed_sum(manifest: Path) -> str | None:
    try:
        data = json.loads(manifest.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        raise SwitchError(f"{manifest}: manifest nie do odczytu ({error})") from error
    value = data.get(FILES_SUM_FIELD)
    return value if isinstance(value, str) and value else None


def verify_release(
    paths: ServicePaths,
    code_id: str,
    version: str,
    run: Runner = run_command,
    trusted_uid: int = 0,
) -> Path:
    """Sprawdza wydanie i zwraca katalog `files/`; każda rozbieżność to `SwitchError`."""
    if not poprawna_wersja(version):
        raise SwitchError(f"niepoprawna nazwa wersji: {version!r}")
    files = paths.release_files(code_id, version)
    release = files.parent
    if not files.is_dir() or files.is_symlink():
        raise SwitchError(f"wersji {version} składnika {code_id} nie ma w rejestrze wydań")
    assert_immutable(release, trusted_uid)
    manifest = release / RELEASE_MANIFEST
    verify_signature(paths, manifest, run)
    try:
        weryfikuj_manifest(files, release / NAZWA_MANIFESTU, _signed_sum(manifest))
    except (BladIntegralnosci, OSError) as error:
        raise SwitchError(str(error)) from error
    return files
