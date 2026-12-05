# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/app-contract-python/src/nexus_app_contract/catalog.py
# Responsibility:   Implements catalog.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Zgodność deklaracji z katalogiem punktów styku lejka (dokument „Cennik i lejek”, rozdział „Punkty styku w aplikacjach”)."""

import json
from collections.abc import Mapping
from functools import cache
from pathlib import Path
from typing import Any

from jsonschema import Draft202012Validator

from nexus_app_contract.schemas import load_schema

SCHEMA_PATH = "extensions/funnel-catalog.schema.json"


class CatalogError(Exception):
    """Plik katalogu jest nieczytelny albo niezgodny ze schematem."""


@cache
def _validator() -> Draft202012Validator:
    return Draft202012Validator(load_schema(SCHEMA_PATH))


def load_catalog(path: Path) -> dict[str, Any]:
    try:
        catalog = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise CatalogError(f"{path}: nie można odczytać katalogu: {exc}") from exc
    problems = [error.message for error in _validator().iter_errors(catalog)]
    if problems:
        raise CatalogError(f"{path}: katalog niezgodny ze schematem: {'; '.join(problems)}")
    return catalog


def _app_errors(
    app: str, spec: Mapping[str, Any], points: Mapping[str, Mapping[str, Any]]
) -> list[str]:
    errors = []
    for identifier in spec["teasers"]:
        point = points.get(identifier)
        if point is None:
            errors.append(
                f"{identifier}: punkt z katalogu lejka nie istnieje w deklaracjach aplikacji {app}"
            )
        elif point["free_behavior"] != "teaser":
            errors.append(f"{identifier}: punkt z katalogu lejka musi mieć free_behavior teaser")
        elif point["premium_provider"] not in spec["providers"]:
            errors.append(
                f"{identifier}: dostawca {point['premium_provider']} spoza katalogu lejka aplikacji {app}"
            )
    return errors


def check_catalog(declarations: list[Mapping[str, Any]], catalog: Mapping[str, Any]) -> list[str]:
    by_app = {declaration["app"]: declaration["extensions"] for declaration in declarations}
    errors = []
    for app, spec in sorted(catalog["apps"].items()):
        if app not in by_app:
            errors.append(f"{app}: brak deklaracji aplikacji wymaganej przez katalog lejka")
            continue
        points = {point["id"]: point for point in by_app[app]}
        if not any(point["free_behavior"] == "teaser" for point in points.values()):
            errors.append(f"{app}: aplikacja nie ma żadnego punktu teaser")
        errors += _app_errors(app, spec, points)
    return errors

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
