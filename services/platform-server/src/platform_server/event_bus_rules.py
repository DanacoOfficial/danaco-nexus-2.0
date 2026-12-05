# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/platform-server/src/platform_server/event_bus_rules.py
# Responsibility:   Implements event_bus_rules.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Plik `users.acl` instancji szyny zdarzeń Valkey, wyprowadzany z rejestru typów zdarzeń.

Uprawnienia składnika wynikają z rejestru typów zdarzeń `registry.json` (zmienna
`DANACO_NEXUS_2_EVENT_REGISTRY_FILE`):
publikuje tylko do strumienia `nexus:events:<id>`, czyta strumienie typów, które konsumują jego
grupy, zapisuje martwe wpisy swoich grup i klucze deduplikacji. Każde uprawnienie to osobny
selektor ACL, bo klucze zwykłego użytkownika obowiązują dla wszystkich jego poleceń naraz.
"""

from __future__ import annotations

import json
import os
import re
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from .errors import BladSzablonu
from .valkey_users import (
    POLECENIA_ADMINISTRATORA,
    PREFIKS_KLUCZY,
    UZYTKOWNIK_ADMINISTRATORA,
    UzytkownikValkey,
    skrot_hasla,
    uzytkownicy,
)

EVENT_REGISTRY_FILE = Path(
    os.environ.get(
        "DANACO_NEXUS_2_EVENT_REGISTRY_FILE",
        Path(__file__).resolve().parents[4] / "contracts" / "schemas" / "events" / "registry.json",
    )
)
# Słownik zawiera nazwę instancji szyny — instancji Valkey z kroku „Valkey z ACL na środowisko”
# (obsługiwane
# środowiska rejestru).
INSTANCES = {"production": "produkcja", "staging": "przedsionki"}
# Wartości pliku wartości instancji; kontrola na żywo porównuje z nimi `CONFIG GET maxmemory`.
MAXMEMORY_BYTES = {"production": 1536 * 1024**2, "staging": 384 * 1024**2}
ADMIN_COMMANDS = (*POLECENIA_ADMINISTRATORA, "+config|get")
BASE_COMMANDS = ("-@all", "+ping")
HASH_PLACEHOLDER = "#<hash>"
STREAM_PREFIX = "nexus:events:"
DEAD_PREFIX = "nexus:events:dead:"
DEDUP_PREFIX = "nexus:dedup:"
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
_SELECTOR = re.compile(r"\([^)]*\)|\S+")
_HASH = re.compile(r"#[0-9a-f]{64}")


@dataclass(frozen=True)
class EventBusAccess:
    """Klasa przechowuje strumienie i klucze składnika bez prefiksu środowiska."""

    publish: str | None
    read: tuple[str, ...]
    dead: tuple[str, ...]
    dedup: str


def load_event_registry(path: Path = EVENT_REGISTRY_FILE) -> dict[str, Any]:
    try:
        registry = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as error:
        raise BladSzablonu(f"{path.name}: niepoprawny JSON ({error})") from error
    if not isinstance(registry.get("groups"), dict) or not isinstance(registry.get("types"), list):
        raise BladSzablonu(f"{path.name}: oczekiwano pól groups i types")
    return registry


def stream_owners(event_registry: dict[str, Any]) -> set[str]:
    return {entry["owner"] for entry in event_registry["types"]}


def component_access(event_registry: dict[str, Any], component_id: str) -> EventBusAccess:
    groups = {g for g, owner in event_registry["groups"].items() if owner == component_id}
    read = {
        f"{STREAM_PREFIX}{entry['owner']}"
        for entry in event_registry["types"]
        if groups & set(entry["consumers"])
    }
    return EventBusAccess(
        publish=f"{STREAM_PREFIX}{component_id}"
        if component_id in stream_owners(event_registry)
        else None,
        read=tuple(sorted(read)),
        dead=tuple(f"{DEAD_PREFIX}{group}" for group in sorted(groups)),
        dedup=f"{DEDUP_PREFIX}{component_id}.*",
    )


def user_rules(user: UzytkownikValkey, access: EventBusAccess) -> list[str]:
    """Reguły użytkownika po nazwie; skrót hasła to `HASH_PLACEHOLDER`."""
    prefix = PREFIKS_KLUCZY[user.srodowisko]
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


def expected_entries(
    components: list[dict[str, Any]], event_registry: dict[str, Any], instance: str
) -> dict[str, list[str]]:
    """Funkcja zwraca oczekiwanych użytkowników instancji (`production` albo `staging`) z
    regułami."""
    entries = {
        UZYTKOWNIK_ADMINISTRATORA: [
            "on",
            HASH_PLACEHOLDER,
            "resetkeys",
            "resetchannels",
            *ADMIN_COMMANDS,
        ]
    }
    for user in uzytkownicy(components, INSTANCES[instance]):
        access = component_access(event_registry, user.skladnik)
        entries[user.nazwa] = user_rules(user, access)
    return entries


def with_hash(rules: list[str], password: str) -> list[str]:
    digest = f"#{skrot_hasla(password)}"
    return [digest if rule == HASH_PLACEHOLDER else rule for rule in rules]


def render_event_bus_acl(
    components: list[dict[str, Any]],
    event_registry: dict[str, Any],
    instance: str,
    component_password: Callable[[UzytkownikValkey], str],
    admin_password: str,
) -> str:
    """Funkcja zwraca treść `users.acl` (tylko wiersze `user`, w wyniku wyłącznie skróty haseł)."""
    users = {u.nazwa: u for u in uzytkownicy(components, INSTANCES[instance])}
    lines = ["user default off"]
    for name, rules in expected_entries(components, event_registry, instance).items():
        is_admin = name == UZYTKOWNIK_ADMINISTRATORA
        password = admin_password if is_admin else component_password(users[name])
        lines.append(" ".join(("user", name, *with_hash(rules, password))))
    return "\n".join(lines) + "\n"


def parse_acl(text: str) -> dict[str, list[str]]:
    """Użytkownik — reguły; selektory w nawiasach zostają jednym elementem."""
    entries: dict[str, list[str]] = {}
    for line in text.splitlines():
        tokens = _SELECTOR.findall(line)
        if len(tokens) >= 2 and tokens[0] == "user":
            entries[tokens[1]] = tokens[2:]
    return entries


def normalize_hash(rules: list[str]) -> list[str]:
    return [HASH_PLACEHOLDER if _HASH.fullmatch(rule) else rule for rule in rules]

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
