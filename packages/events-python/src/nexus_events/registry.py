# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/events-python/src/nexus_events/registry.py
# Responsibility:   Implements registry.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Rejestr typów zdarzeń (`contracts/events/registry.json`): kto publikuje i kto czyta."""

from dataclasses import dataclass
from functools import cache
from typing import Any

from nexus_api_contracts.contracts_data import load_json

REGISTRY_FILE = "events/registry.json"


class RegistryViolationError(ValueError):
    """Błąd oznacza publikację albo odczyt sprzeczne z rejestrem typów."""


@dataclass(frozen=True)
class EventType:
    name: str
    owner: str
    sources: tuple[str, ...]
    data_version: int
    object_id_required: bool
    consumers: tuple[str, ...]
    status: str


class EventRegistry:
    def __init__(self, document: dict[str, Any]):
        self.groups: dict[str, str] = dict(document["groups"])
        self.types: dict[str, EventType] = {
            entry["type"]: EventType(
                name=entry["type"],
                owner=entry["owner"],
                sources=tuple(entry["source"]),
                data_version=entry["data_version"],
                object_id_required=entry["object_id_required"],
                consumers=tuple(entry["consumers"]),
                status=entry["status"],
            )
            for entry in document["types"]
        }

    def event_type(self, name: str) -> EventType:
        try:
            return self.types[name]
        except KeyError:
            raise RegistryViolationError(f"typ spoza rejestru: {name}") from None

    def check_publication(self, name: str, source: str) -> EventType:
        entry = self.event_type(name)
        if source not in entry.sources:
            raise RegistryViolationError(
                f"źródło {source} niedozwolone dla {name}; dozwolone: {', '.join(entry.sources)}"
            )
        return entry

    def group_owner(self, group: str) -> str:
        try:
            return self.groups[group]
        except KeyError:
            raise RegistryViolationError(f"grupa spoza rejestru: {group}") from None

    def streams_of_group(self, group: str) -> tuple[str, ...]:
        """Właściciele strumieni, z których grupa czyta typy ze swoją pozycją na liście
        konsumentów."""
        self.group_owner(group)
        return tuple(sorted({t.owner for t in self.types.values() if group in t.consumers}))

    def groups_of_component(self, component_id: str) -> tuple[str, ...]:
        return tuple(sorted(g for g, owner in self.groups.items() if owner == component_id))


@cache
def default_registry() -> EventRegistry:
    return EventRegistry(load_json(REGISTRY_FILE))

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
