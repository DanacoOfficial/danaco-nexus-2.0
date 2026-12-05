# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/events-python/src/nexus_events/acl.py
# Responsibility:   Implements acl.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Uprawnienia składnika na szynie wyprowadzone z rejestru typów (`nexus-events acl`).

Ta sama reguła co w `apps/services/event_bus_acl.py` (test `tests/test_event_bus_acl_parity.py`
pilnuje zgodności): publikacja tylko do własnego strumienia, odczyt strumieni typów, które
konsumują grupy składnika, zapis martwych wpisów jego grup i kluczy deduplikacji.
"""

from dataclasses import dataclass

from nexus_events.registry import EventRegistry
from nexus_events.streams import DEAD_ROOT, DEDUP_ROOT, STREAM_ROOT, key_prefix

READ_COMMANDS = (
    "+xreadgroup",
    "+xack",
    "+xautoclaim",
    "+xpending",
    "+xinfo|stream",
    "+xinfo|groups",
    "+xgroup|create",
    "+xgroup|createconsumer",
)
BASE_COMMANDS = ("-@all", "+ping")
HASH_PLACEHOLDER = "#<hash>"


@dataclass(frozen=True)
class ComponentAccess:
    """Klasa przechowuje strumienie i klucze składnika bez prefiksu środowiska."""

    publish: str | None
    read: tuple[str, ...]
    dead: tuple[str, ...]
    dedup: str


def component_access(registry: EventRegistry, component_id: str) -> ComponentAccess:
    groups = set(registry.groups_of_component(component_id))
    read = {
        f"{STREAM_ROOT}{entry.owner}"
        for entry in registry.types.values()
        if groups & set(entry.consumers)
    }
    owners = {entry.owner for entry in registry.types.values()}
    return ComponentAccess(
        publish=f"{STREAM_ROOT}{component_id}" if component_id in owners else None,
        read=tuple(sorted(read)),
        dead=tuple(f"{DEAD_ROOT}{group}" for group in sorted(groups)),
        dedup=f"{DEDUP_ROOT}{component_id}.*",
    )


def user_rules(registry: EventRegistry, component_id: str, environment: str) -> list[str]:
    """Reguły użytkownika składnika w środowisku; skrót hasła to `HASH_PLACEHOLDER`."""
    prefix = key_prefix(environment)
    access = component_access(registry, component_id)
    selectors = []
    if access.publish:
        selectors.append(f"(+xadd ~{prefix}{access.publish})")
    if access.read:
        keys = " ".join(f"~{prefix}{stream}" for stream in access.read)
        selectors.append(f"({' '.join(READ_COMMANDS)} {keys})")
    if access.dead:
        keys = " ".join(f"~{prefix}{stream}" for stream in access.dead)
        selectors.append(f"(+xadd {keys})")
    selectors.append(f"(+set ~{prefix}{access.dedup})")
    return ["on", HASH_PLACEHOLDER, "resetkeys", "resetchannels", *BASE_COMMANDS, *selectors]


def render_acl_lines(
    registry: EventRegistry, environment: str, user_prefix: str = "nexus_"
) -> list[str]:
    """Funkcja zwraca wiersze `user …` dla wszystkich składników rejestru (bez wiersza
    administratora)."""
    owners = sorted({*registry.groups.values(), *(t.owner for t in registry.types.values())})
    return [
        " ".join(
            ("user", f"{user_prefix}{component}", *user_rules(registry, component, environment))
        )
        for component in owners
    ]

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
