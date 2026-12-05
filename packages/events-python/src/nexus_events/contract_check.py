# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/events-python/src/nexus_events/contract_check.py
# Responsibility:   Implements contract_check.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Kontrola `nexus-contract check-events`: deklaracja i kod składnika kontra rejestr typów
zdarzeń."""

import json
from collections.abc import Iterator
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from jsonschema import Draft202012Validator
from nexus_api_contracts.contracts_data import contracts_dir

from nexus_events.contract_scan import scan_directory

DECLARATION_SCHEMA_FILE = "declaration.schema.json"


class ContractCheckError(Exception):
    """Plik kontraktu albo deklaracja nie dają się odczytać."""


@dataclass
class EventContracts:
    """Klasa przechowuje rejestr, listę pól zakazanych i schematy `data` z jednego katalogu
    `contracts/events`."""

    directory: Path
    groups: dict[str, str] = field(default_factory=dict)
    types: dict[str, dict[str, Any]] = field(default_factory=dict)
    forbidden_fields: frozenset[str] = frozenset()
    exceptions: list[dict[str, Any]] = field(default_factory=list)

    @classmethod
    def load(cls, directory: Path | None = None) -> "EventContracts":
        directory = directory or contracts_dir() / "events"
        registry = _read_json(directory / "registry.json")
        forbidden = _read_json(directory / "forbidden-fields.json")
        return cls(
            directory=directory,
            groups=dict(registry["groups"]),
            types={entry["type"]: entry for entry in registry["types"]},
            forbidden_fields=frozenset(forbidden["fields"]),
            exceptions=list(forbidden["exceptions"]),
        )

    def allowed_forbidden(self, event_type: str) -> set[str]:
        return {
            item["field"]
            for item in self.exceptions
            if any(_type_matches(pattern, event_type) for pattern in item["types"])
        }


def _type_matches(pattern: str, event_type: str) -> bool:
    return event_type == pattern or (pattern.endswith("*") and event_type.startswith(pattern[:-1]))


def _read_json(path: Path) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        raise ContractCheckError(f"{path}: {error}") from error


def _property_names(node: Any) -> Iterator[str]:
    if isinstance(node, dict):
        for key, value in node.items():
            if key == "properties" and isinstance(value, dict):
                yield from value
                for child in value.values():
                    yield from _property_names(child)
            else:
                yield from _property_names(value)
    elif isinstance(node, list):
        for item in node:
            yield from _property_names(item)


def load_declaration(path: Path) -> dict[str, Any]:
    declaration = _read_json(path)
    schema = _read_json(contracts_dir() / "events" / DECLARATION_SCHEMA_FILE)
    errors = sorted(
        f"{'/'.join(map(str, e.absolute_path)) or '(korzeń)'}: {e.message}"
        for e in Draft202012Validator(schema).iter_errors(declaration)
    )
    if errors:
        raise ContractCheckError(f"{path}: deklaracja niezgodna ze schematem: {'; '.join(errors)}")
    return declaration


def check_data_schema(contracts: EventContracts, event_type: str) -> list[str]:
    entry = contracts.types[event_type]
    path = contracts.directory / entry["data_schema"]
    try:
        schema = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        return [f"{event_type}: schemat {entry['data_schema']} nieczytelny: {error}"]
    names = set(_property_names(schema))
    banned = sorted((names & contracts.forbidden_fields) - contracts.allowed_forbidden(event_type))
    return [
        f"{event_type}: schemat {entry['data_schema']} zawiera pole zakazane: {name}"
        for name in banned
    ]


def check_publication(
    contracts: EventContracts, component: str, event_type: str, source: str | None, where: str
) -> list[str]:
    entry = contracts.types.get(event_type)
    if entry is None:
        return [f"{where}: typ spoza rejestru: {event_type}"]
    problems = []
    if entry["owner"] != component:
        problems.append(
            f"{where}: typ {event_type} należy do {entry['owner']}, a publikuje go {component}"
        )
    if source is None:
        problems.append(f"{where}: publikacja {event_type} bez literału source")
    elif source not in entry["source"]:
        problems.append(
            f"{where}: source {source} spoza listy typu {event_type}: {', '.join(entry['source'])}"
        )
    return problems


def check_consumption(
    contracts: EventContracts, component: str, group: str, event_types: list[str], where: str
) -> list[str]:
    owner = contracts.groups.get(group)
    if owner is None:
        return [f"{where}: grupa spoza rejestru (groups): {group}"]
    problems = []
    if owner != component:
        problems.append(f"{where}: grupa {group} należy do {owner}, a używa jej {component}")
    for event_type in event_types:
        entry = contracts.types.get(event_type)
        if entry is None:
            problems.append(f"{where}: typ spoza rejestru: {event_type}")
        elif group not in entry["consumers"]:
            problems.append(
                f"{where}: grupa {group} bez wpisu na liście konsumentów typu {event_type}"
            )
    return problems


def check_repository(
    contracts: EventContracts, declaration: dict[str, Any], source_root: Path | None
) -> list[str]:
    component = declaration["component"]
    if component not in set(contracts.groups.values()) | {
        e["owner"] for e in contracts.types.values()
    }:
        return [f"deklaracja: składnik spoza rejestru: {component}"]
    problems: list[str] = []
    referenced: set[str] = set()
    for item in declaration["publishes"]:
        referenced.add(item["type"])
        problems += check_publication(
            contracts, component, item["type"], item["source"], "deklaracja publishes"
        )
    for item in declaration["consumes"]:
        referenced.update(item["types"])
        problems += check_consumption(
            contracts, component, item["group"], item["types"], "deklaracja consumes"
        )
    if source_root is not None:
        publications, groups, unreadable = scan_directory(source_root)
        problems += [f"{path}: plik pominięty przy skanowaniu" for path in unreadable]
        for found in publications:
            referenced.add(found.event_type)
            problems += check_publication(
                contracts, component, found.event_type, found.source, found.location
            )
        for found in groups:
            problems += check_consumption(contracts, component, found.group, [], found.location)
    for event_type in sorted(referenced & contracts.types.keys()):
        problems += check_data_schema(contracts, event_type)
    return problems


def check_registry(contracts: EventContracts) -> list[str]:
    problems: list[str] = []
    for event_type in sorted(contracts.types):
        problems += check_data_schema(contracts, event_type)
    return problems

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
