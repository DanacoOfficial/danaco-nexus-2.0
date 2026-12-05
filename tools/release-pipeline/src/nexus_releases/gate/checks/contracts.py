# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           tools/release-pipeline/src/nexus_releases/gate/checks/contracts.py
# Responsibility:   Implements contracts.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Kontrole „Schematy kontraktów” oraz „Schematy rejestru aplikacji i rozszerzeń”: schematy kontraktów (OpenAPI, zdarzenia) oraz rejestru aplikacji i rozszerzeń."""

from __future__ import annotations

import json
import re
from pathlib import Path

from ..context import Context
from ..registry import check
from ..result import Outcome
from ..run import run_command, tool_version
from .base_version import base_version_directory
from .commands import tail

OPENAPI = "openapi/openapi.json"
OPENAPI_IN_ARTIFACT = "files/openapi/openapi.json"
EVENTS_DIRECTORY = "contracts/events"
EVENT_NAME = re.compile(r"[a-z][a-z0-9_.-]*\.v[1-9]\d*\.json")
METASCHEMA_2020_12 = "https://json-schema.org/draft/2020-12/schema"
SCHEMA_ERROR_MARKER = "SchemaError"


def _major_version(file: Path) -> int:
    return int(str(json.loads(file.read_text(encoding="utf-8"))["info"]["version"]).split(".")[0])


def _openapi_notes(context: Context) -> list[str]:
    file = context.directory / OPENAPI
    if not file.is_file():
        return [f"brak pliku {OPENAPI}"]
    document = json.loads(file.read_text(encoding="utf-8"))
    notes = []
    if not str(document.get("openapi", "")).startswith("3.1"):
        notes.append(f"{OPENAPI}: wymagany OpenAPI 3.1, jest `{document.get('openapi')}`")
    result = run_command(["oasdiff", "validate", str(file)], context.directory, limit_s=120)
    if not result.ok:
        notes.append(f"oasdiff validate (kod {result.code}): {tail(result.output)}")
    return notes + _breaking_change_notes(context, file)


def _breaking_change_notes(context: Context, file: Path) -> list[str]:
    version = base_version_directory(context)
    base = None if version is None else version / OPENAPI_IN_ARTIFACT
    if base is None or not base.is_file():
        return []
    if _major_version(file) > _major_version(base):
        return []
    result = run_command(
        ["oasdiff", "breaking", str(base), str(file), "--fail-on", "ERR"],
        context.directory,
        limit_s=120,
    )
    if result.ok:
        return []
    return [f"zmiana łamiąca bez podniesienia wersji głównej kontraktu: {tail(result.output, 800)}"]


def _event_notes(context: Context) -> list[str]:
    notes = []
    for file in context.tracked(f"{EVENTS_DIRECTORY}/*.json"):
        path = context.relative(file)
        if not EVENT_NAME.fullmatch(file.name):
            notes.append(f"{path}: nazwa spoza wzorca <type>.v<data_version>.json")
            continue
        schema = json.loads(file.read_text(encoding="utf-8"))
        if schema.get("$schema") != METASCHEMA_2020_12:
            notes.append(f"{path}: `$schema` inny niż {METASCHEMA_2020_12}")
            continue
        sample = context.work_dir / "sample.json"
        sample.write_text("{}", encoding="utf-8")
        result = run_command(
            ["jsonschema", "-o", "pretty", "-i", str(sample), str(file)],
            context.directory,
            limit_s=60,
            env={"PYTHONWARNINGS": "ignore::DeprecationWarning"},
        )
        if SCHEMA_ERROR_MARKER in result.output:
            notes.append(f"{path}: nieprawidłowy schemat JSON: {tail(result.output, 300)}")
    return notes


@check(19, "Schematy kontraktów", kinds={"service"})
def contract_schemas(context: Context) -> Outcome:
    notes = _openapi_notes(context) + _event_notes(context)
    version = tool_version("oasdiff", context.directory, "--version")
    return Outcome.from_notes("oasdiff, jsonschema", notes, version)

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
