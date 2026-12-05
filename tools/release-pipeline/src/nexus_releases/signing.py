# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           tools/release-pipeline/src/nexus_releases/signing.py
# Responsibility:   Implements signing.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Podpis i weryfikacja manifestu wersji: `cosign sign-blob` kluczem rejestru, bez dziennika
przejrzystości."""

from __future__ import annotations

from pathlib import Path

from .errors import ReleaseError
from .gate.run import run_command

BUNDLE_FILE = "manifest.json.bundle"
COSIGN_TIMEOUT_S = 120
PASSWORD_VARIABLE = "COSIGN_PASSWORD"  # noqa: S105  nazwa zmiennej, nie wartość


def _tail(output: str) -> str:
    return output.strip()[-300:]


def sign(manifest: Path, key: Path, password_file: Path) -> Path:
    """Zapisuje `manifest.json.bundle` obok manifestu; hasło klucza trafia tylko do środowiska
    cosign."""
    bundle = manifest.with_name(BUNDLE_FILE)
    try:
        password = password_file.read_text(encoding="utf-8").strip()
    except OSError as error:
        raise ReleaseError(
            f"Brak odczytu hasła klucza podpisu ({password_file}): {error}"
        ) from error
    result = run_command(
        [
            "cosign",
            "sign-blob",
            "--key",
            str(key),
            "--bundle",
            str(bundle),
            "--use-signing-config=false",
            "--tlog-upload=false",
            "--yes",
            str(manifest),
        ],
        manifest.parent,
        limit_s=COSIGN_TIMEOUT_S,
        env={PASSWORD_VARIABLE: password},
    )
    if not result.ok or not bundle.is_file():
        raise ReleaseError(f"cosign sign-blob (kod {result.code}): {_tail(result.output)}")
    return bundle


def verify(manifest: Path, public_key: Path) -> None:
    """Funkcja wywołuje `cosign verify-blob` kluczem publicznym; odmawia przy każdym kodzie różnym
    od 0."""
    bundle = manifest.with_name(BUNDLE_FILE)
    result = run_command(
        [
            "cosign",
            "verify-blob",
            "--key",
            str(public_key),
            "--bundle",
            str(bundle),
            "--insecure-ignore-tlog",
            str(manifest),
        ],
        manifest.parent,
        limit_s=COSIGN_TIMEOUT_S,
    )
    if not result.ok:
        raise ReleaseError(f"Podpis manifestu nie przechodzi weryfikacji: {_tail(result.output)}")

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
