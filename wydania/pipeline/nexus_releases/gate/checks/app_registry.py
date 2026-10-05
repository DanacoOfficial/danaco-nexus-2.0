"""Kontrola 30: schematy rejestru aplikacji i rozszerzeń (`app.manifest.json`, `extensions*.json`)."""

from __future__ import annotations

from ..context import Context
from ..registry import check
from ..result import Outcome
from ..run import run_command
from .commands import tail

#: (plik w repozytorium, schemat w `nexus-platform/contracts/`, warstwy dozwolone: None = każda)
REGISTRY_FILES = (
    ("app.manifest.json", "app-registry.schema.json", None),
    ("extensions/premium.json", "extensions/premium-extensions.schema.json", "non-premium"),
    ("extensions.json", "extensions/extensions.schema.json", "premium"),
)
ERROR_FORMAT = "{error.json_path}\t{error.message}\n"


def _layer_allowed(layer: str, rule: str | None) -> bool:
    if rule == "premium":
        return layer == "premium"
    if rule == "non-premium":
        return layer != "premium"
    return True


@check(30, "Schematy rejestru aplikacji i rozszerzeń")
def registry_schemas(context: Context) -> Outcome:
    if "web" not in context.profiles and "service" not in context.kinds:
        return Outcome.skipped("poza profilem web i rodzajem service")
    notes: list[str] = []
    warnings: list[str] = []
    checked = 0
    for name, schema, rule in REGISTRY_FILES:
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
        result = run_command(
            ["jsonschema", "-F", ERROR_FORMAT, "-i", str(file), str(path)],
            context.directory,
            limit_s=60,
            env={"PYTHONWARNINGS": "ignore::DeprecationWarning"},
        )
        if not result.ok:
            notes.append(f"{name} niezgodny ze schematem {schema}: {tail(result.output, 600)}")
    return Outcome.from_notes("jsonschema", notes, "", warnings=warnings, files=checked)
