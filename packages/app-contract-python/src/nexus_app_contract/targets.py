# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/app-contract-python/src/nexus_app_contract/targets.py
# Responsibility:   Implements targets.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Generator listy celów usług Premium `premium-targets.json` z rejestru aplikacji."""

from typing import Any
from urllib.parse import urlsplit

from jsonschema import Draft202012Validator

from nexus_app_contract.schemas import load_schema

REGISTRY_SCHEMA_PATH = "app-registry.schema.json"
TARGETS_SCHEMA_PATH = "extensions/premium-targets.schema.json"
AGENT_ID = "agent"


class RegistryError(ValueError):
    pass


def _check_registry(registry: Any) -> None:
    errors = list(Draft202012Validator(load_schema(REGISTRY_SCHEMA_PATH)).iter_errors(registry))
    if errors:
        first = errors[0]
        where = "/".join(str(part) for part in first.absolute_path) or "rejestr"
        raise RegistryError(f"rejestr aplikacji niezgodny ze schematem ({where}): {first.message}")


def _target(entry: dict[str, Any]) -> dict[str, str]:
    parts = urlsplit(entry["url"])
    return {
        "id": entry["id"],
        "host": parts.hostname or "",
        "base_path": parts.path.rstrip("/"),
        "api_prefix": f"/api/{entry['id']}/v1/",
    }


def build_targets(registry: Any) -> dict[str, Any]:
    _check_registry(registry)
    premium = sorted(
        (app for app in registry["apps"] if app["kind"] == "premium"), key=lambda a: a["order"]
    )
    if AGENT_ID not in {app["id"] for app in premium}:
        raise RegistryError("rejestr aplikacji nie zawiera usługi Premium agent")
    return {
        "schema_version": 1,
        "actions_path": f"/api/{AGENT_ID}/v1/actions",
        "targets": [_target(app) for app in premium],
    }


def validate_targets(document: Any) -> list[str]:
    validator = Draft202012Validator(load_schema(TARGETS_SCHEMA_PATH))
    return [error.message for error in validator.iter_errors(document)]

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
