# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           tools/release-pipeline/src/nexus_releases/gate/checks/secrets_scan.py
# Responsibility:   Implements secrets_scan.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Kontrola „Sekrety w historii”: sekrety w całej historii git (gitleaks)."""

from __future__ import annotations

import json
import tomllib

from ..context import Context
from ..registry import check
from ..result import Outcome
from ..run import run_command, tool_version

ALLOWED_RULE = "generic-api-key"


def _config_notes(context: Context) -> list[str]:
    """Wyjątki `billing-gitleaks.toml` wolno kierować tylko na regułę `generic-api-key`."""
    file = context.directory / "billing-gitleaks.toml"
    if not file.is_file():
        return []
    config = tomllib.loads(file.read_text(encoding="utf-8"))
    notes: list[str] = []
    if not config.get("extend", {}).get("useDefault"):
        notes.append("billing-gitleaks.toml: brak `[extend] useDefault = true`")
    if "allowlist" in config:
        notes.append("billing-gitleaks.toml: globalny `[allowlist]` jest zakazany; użyj `targetRules`")
    for exception in config.get("allowlists", []):
        if exception.get("targetRules") != [ALLOWED_RULE]:
            notes.append(f"billing-gitleaks.toml: wyjątek spoza reguły `{ALLOWED_RULE}`")
    return notes


def _shallow_clone(context: Context) -> bool:
    result = run_command(
        ["git", "rev-parse", "--is-shallow-repository"], context.directory, limit_s=30
    )
    return result.output.strip() == "true"


@check(3, "Sekrety w historii")
def secrets(context: Context) -> Outcome:
    notes = _config_notes(context)
    if not context.local and _shallow_clone(context):
        notes.append("płytki klon: kontrola jakości wymaga pełnej historii (fetch-depth: 0)")
    report = context.work_dir / "gitleaks.json"
    command = ["gitleaks", "git", "--no-banner", "--redact", "--report-format", "json"]
    command += ["--report-path", str(report)]
    if (context.directory / "billing-gitleaks.toml").is_file():
        command += ["--config", "billing-gitleaks.toml"]
    # W repozytorium wspólnym składnik to podkatalog: historia tylko jego plików.
    command += ["--log-opts", "--full-history --all -- ."]
    result = run_command([*command, "."], context.directory)
    findings = 0
    if report.is_file():
        findings = len(json.loads(report.read_text(encoding="utf-8")))
    if findings:
        notes.append(f"gitleaks: {findings} znalezisk (wartości zredagowane)")
    elif not result.ok:
        notes.append(f"gitleaks zakończył się kodem {result.code}: {result.output.strip()[-300:]}")
    version = tool_version("gitleaks", context.directory, "version")
    return Outcome.from_notes("gitleaks", notes, version, findings=findings)

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
