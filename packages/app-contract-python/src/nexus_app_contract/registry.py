# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/app-contract-python/src/nexus_app_contract/registry.py
# Responsibility:   Implements registry.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Składanie `registry/extensions.json` z deklaracji aplikacji i rejestracji usług Premium."""

import re
from collections import Counter
from collections.abc import Iterable, Mapping
from pathlib import Path
from typing import Any

from nexus_app_contract.extensions import SPECIFICATION
from nexus_app_contract.schemas import contracts_dir

_EVENT_FILE = re.compile(r"^(?P<type>.+)\.v\d+\.json$")


def load_event_types(events_dir: Path | None = None) -> set[str]:
    directory = events_dir if events_dir is not None else contracts_dir() / "events"
    if not directory.is_dir():
        raise FileNotFoundError(f"brak katalogu rejestru zdarzeń: {directory}")
    types = set()
    for path in directory.iterdir():
        match = _EVENT_FILE.match(path.name)
        if match:
            types.add(match["type"])
    return types


def _points(declarations: Iterable[Mapping[str, Any]]) -> list[Mapping[str, Any]]:
    return [point for declaration in declarations for point in declaration["extensions"]]


def _duplicates(points: list[Mapping[str, Any]]) -> list[str]:
    counts = Counter(point["id"] for point in points)
    return [
        f"{identifier}: identyfikator punktu zadeklarowany {count} razy; musi być unikalny w ekosystemie ({SPECIFICATION})"
        for identifier, count in sorted(counts.items())
        if count > 1
    ]


def _funnel_errors(points: list[Mapping[str, Any]], event_types: set[str]) -> list[str]:
    errors = []
    for point in points:
        for stage, event in sorted(point["funnel"].items()):
            if event not in event_types:
                errors.append(
                    f"{point['id']}: zdarzenie lejka {stage} {event!r} nie istnieje w rejestrze zdarzeń ({SPECIFICATION})"
                )
    return errors


def _registration_errors(
    registrations: list[Mapping[str, Any]], points: dict[str, Mapping[str, Any]]
) -> list[str]:
    errors = []
    seen: set[str] = set()
    for registration in registrations:
        service = registration["service"]
        for entry in registration["extensions"]:
            identifier = entry["extension_id"]
            point = points.get(identifier)
            if point is None:
                errors.append(
                    f"{service}: rejestracja wskazuje nieistniejący punkt {identifier} ({SPECIFICATION})"
                )
            elif point["premium_provider"] != service:
                errors.append(
                    f"{identifier}: rejestruje {service}, a deklaracja wskazuje dostawcę "
                    f"{point['premium_provider']} ({SPECIFICATION})"
                )
            if identifier in seen:
                errors.append(
                    f"{identifier}: punkt zarejestrowany więcej niż raz ({SPECIFICATION})"
                )
            seen.add(identifier)
    return errors


def _active_without_registration(
    points: list[Mapping[str, Any]], registered: set[str]
) -> list[str]:
    return [
        f"{point['id']}: status active wymaga rejestracji dostawcy ({SPECIFICATION})"
        for point in points
        if point["status"] == "active" and point["id"] not in registered
    ]


def _merge(point: Mapping[str, Any], entry: Mapping[str, Any]) -> dict[str, Any]:
    registration = {key: value for key, value in entry.items() if key != "extension_id"}
    merged = {key: value for key, value in point.items() if key != "premium_provider"}
    merged["service"] = point["premium_provider"]
    merged["registration"] = registration
    return merged


def build_registry(
    declarations: list[Mapping[str, Any]],
    registrations: list[Mapping[str, Any]],
    event_types: set[str],
) -> tuple[dict[str, Any], list[str]]:
    """Zwraca rejestr i listę błędów; przy niepustej liście rejestr nie nadaje się do zapisu."""
    points = _points(declarations)
    by_id = {point["id"]: point for point in points}
    errors = _duplicates(points) + _funnel_errors(points, event_types)
    errors += _registration_errors(registrations, by_id)
    entries = {
        item["extension_id"]: item
        for registration in registrations
        for item in registration["extensions"]
    }
    errors += _active_without_registration(points, set(entries))
    registered = [_merge(by_id[key], entries[key]) for key in sorted(entries) if key in by_id]
    unregistered = sorted(set(by_id) - set(entries))
    registry = {"schema_version": 1, "extensions": registered, "unregistered": unregistered}
    return registry, errors

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
