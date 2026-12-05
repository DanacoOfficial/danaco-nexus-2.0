# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           tests/integration/home/test_declarations.py
# Responsibility:   Implements test_declarations.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
import json
from pathlib import Path
from typing import Any

from jsonschema import Draft202012Validator

REPOSITORY = Path(__file__).resolve().parents[3]
ROOT = REPOSITORY / "apps" / "account-panel-web"
PLATFORM_CONTRACTS = REPOSITORY / "contracts" / "schemas" / "account-panel"


def load_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def validation_errors(schema: Any, document: Any) -> list[str]:
    validator = Draft202012Validator(schema)
    return [
        f"{'/'.join(map(str, error.path))}: {error.message}"
        for error in validator.iter_errors(document)
    ]


def test_manifest_matches_app_registry_schema() -> None:
    registry_schema = load_json(PLATFORM_CONTRACTS / "app-registry.schema.json")
    manifest_schema = {"$ref": "#/$defs/manifest", "$defs": registry_schema["$defs"]}
    assert validation_errors(manifest_schema, load_json(ROOT / "app.manifest.json")) == []


def test_premium_extensions_match_schema() -> None:
    schema = load_json(PLATFORM_CONTRACTS / "premium-extensions.schema.json")
    assert validation_errors(schema, load_json(ROOT / "extensions" / "premium.json")) == []


def test_manifest_identifies_home_component() -> None:
    assert load_json(ROOT / "app.manifest.json")["id"] == "home"
    assert load_json(ROOT / "extensions" / "premium.json")["app"] == "home"


def test_invalid_manifest_is_rejected() -> None:
    registry_schema = load_json(PLATFORM_CONTRACTS / "app-registry.schema.json")
    manifest_schema = {"$ref": "#/$defs/manifest", "$defs": registry_schema["$defs"]}
    manifest = load_json(ROOT / "app.manifest.json") | {"kind": "unknown"}
    assert validation_errors(manifest_schema, manifest) != []


def test_python_version_is_pinned_to_3_12() -> None:
    assert (REPOSITORY / ".python-version").read_text(encoding="utf-8").strip() == "3.12"

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
