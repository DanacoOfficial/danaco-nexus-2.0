# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           tools/release-pipeline/src/nexus_releases/gate/checks/app_registry.py
# Responsibility:   Implements app_registry.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Kontrola „Schematy rejestru aplikacji i rozszerzeń”: schematy rejestru aplikacji i rozszerzeń
(`app.manifest.json`, `extensions*.json`)."""

from __future__ import annotations

import json
import tempfile
from pathlib import Path

from ..context import Context
from ..registry import check
from ..result import Outcome
from ..run import run_command
from .commands import tail

#: Każda pozycja zawiera plik w repozytorium, schemat w `contracts/schemas/`, dozwoloną warstwę (None oznacza każdą) i definicję w schemacie, którą waliduje plik (None oznacza cały schemat).
REGISTRY_FILES = (
    ("app.manifest.json", "app-registry.schema.json", None, "manifest"),
    ("extensions/premium.json", "extensions/premium-extensions.schema.json", "non-premium", None),
    ("extensions.json", "extensions/extensions.schema.json", "premium", None),
)
ERROR_FORMAT = "{error.json_path}\t{error.message}\n"


def _layer_allowed(layer: str, rule: str | None) -> bool:
    if rule == "premium":
        return layer == "premium"
    if rule == "non-premium":
        return layer != "premium"
    return True


def _definition_schema(schema: Path, definition: str, directory: Path) -> Path:
    """Schemat z tym samym `$id` i `$defs`, którego korzeniem jest wskazana definicja."""
    content = json.loads(schema.read_text(encoding="utf-8"))
    wrapper = {key: content[key] for key in ("$schema", "$id", "$defs") if key in content}
    wrapper["$ref"] = f"#/$defs/{definition}"
    target = directory / schema.name
    target.write_text(json.dumps(wrapper), encoding="utf-8")
    return target


@check(30, "Schematy rejestru aplikacji i rozszerzeń")
def registry_schemas(context: Context) -> Outcome:
    if "web" not in context.profiles and "service" not in context.kinds:
        return Outcome.skipped("poza profilem web i rodzajem service")
    notes: list[str] = []
    warnings: list[str] = []
    checked = 0
    for name, schema, rule, definition in REGISTRY_FILES:
        file = context.directory / name
        if not file.is_file():
            continue
        checked += 1
        if not _layer_allowed(context.layer, rule):
            notes.append(f"{name}: niedozwolony w repozytorium warstwy {context.layer}")
            continue
        path = (context.platform_contracts or context.directory) / schema
        if not path.is_file():
            warnings.append(f"{name}: brak schematu {schema} w contracts/ platformy")
            continue
        with tempfile.TemporaryDirectory() as temporary:
            if definition:
                path = _definition_schema(path, definition, Path(temporary))
            result = run_command(
                ["jsonschema", "-F", ERROR_FORMAT, "-i", str(file), str(path)],
                context.directory,
                limit_s=60,
                env={"PYTHONWARNINGS": "ignore::DeprecationWarning"},
            )
        if not result.ok:
            notes.append(f"{name} niezgodny ze schematem {schema}: {tail(result.output, 600)}")
    return Outcome.from_notes("jsonschema", notes, "", warnings=warnings, files=checked)

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
