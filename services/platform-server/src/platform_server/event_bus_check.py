# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/platform-server/src/platform_server/event_bus_check.py
# Responsibility:   Implements event_bus_check.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Kontrola „szyna zdarzeń”: plik ACL, gniazdo, ustawienia instancji i skuteczne uprawnienia.

Uprawnienia sprawdza `ACL DRYRUN` jako administrator instancji (polecenia nie są wykonywane,
hasła składników nie są potrzebne). Modułem kieruje `doctor` (kontrola `event-bus`) albo
`python -m server.event_bus_check --environment production|test|staging`.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Any

from .errors import BladSzablonu
from .event_bus_paths import acl_path, admin_password_path, socket_path
from .event_bus_rules import (
    INSTANCES,
    MAXMEMORY_BYTES,
    STREAM_PREFIX,
    component_access,
    expected_entries,
    load_event_registry,
    normalize_hash,
    parse_acl,
    stream_owners,
)
from .files import czytaj
from .registry import wczytaj_rejestr
from .secrets_manifest import KORZEN_SRODOWISK
from .valkey_acl_check import kontrola_gniazda
from .valkey_client import BladOdpowiedzi, Odpowiedz, jako_uzytkownik
from .valkey_users import (
    PREFIKS_KLUCZY,
    UZYTKOWNIK_ADMINISTRATORA,
    UzytkownikValkey,
    skrot_poprawny,
    uzytkownicy,
)

CHECK_NAME = "szyna zdarzeń"
EXPECTED_SETTINGS = {
    "appendonly": "yes",
    "appendfsync": "everysec",
    "maxmemory-policy": "noeviction",
    "port": "0",
}
# Słownik mapuje środowisko wywołania doctora na instancję szyny i klucz środowiska rejestru.
ENVIRONMENTS = {
    "production": ("production", "produkcja"),
    "test": ("staging", "test"),
    "staging": ("staging", "przedsionek"),
}
_PROBE_PAYLOAD = ("*", "field", "value")


def check_file(
    text: str, components: list[dict[str, Any]], event_registry: dict[str, Any], instance: str
) -> list[str]:
    """Problemy w `users.acl`; pusta lista oznacza zgodność z rejestrem typów."""
    entries = parse_acl(text)
    problems = []
    if "off" not in entries.get("default", []):
        problems.append("default: użytkownik domyślny musi być wyłączony (`user default off`)")
    expected = expected_entries(components, event_registry, instance)
    for name, rules in expected.items():
        if name not in entries:
            problems.append(f"{name}: brak użytkownika z rejestru")
            continue
        hashes = [r for r in entries[name] if r.startswith("#")]
        if len(hashes) != 1 or not skrot_poprawny(hashes[0]):
            problems.append(f"{name}: oczekiwano jednego skrótu hasła SHA-256")
        if normalize_hash(entries[name]) != rules:
            problems.append(f"{name}: reguły inne niż wynikające z rejestru typów")
    extra = sorted(set(entries) - {"default", *expected})
    return problems + [f"{name}: użytkownik spoza rejestru" for name in extra]


def _decode(answer: Odpowiedz) -> str:
    if isinstance(answer, bytes):
        return answer.decode("utf-8")
    return str(answer)


def check_settings(socket: str, admin_password: str, instance: str) -> list[str]:
    settings = {**EXPECTED_SETTINGS, "maxmemory": str(MAXMEMORY_BYTES[instance])}
    commands = [("CONFIG", "GET", name) for name in settings]
    answers = jako_uzytkownik(socket, UZYTKOWNIK_ADMINISTRATORA, admin_password, commands)
    if len(answers) != len(commands):
        return [f"{socket}: administrator szyny nie został uwierzytelniony"]
    problems = []
    for (name, expected), answer in zip(settings.items(), answers, strict=True):
        actual = _decode(answer[1]) if isinstance(answer, list) and len(answer) == 2 else "?"
        if actual != expected:
            problems.append(f"{name}: {actual}, oczekiwano {expected}")
    return problems


def _write_probe(user: UzytkownikValkey, stream: str) -> tuple[str, ...]:
    return ("ACL", "DRYRUN", user.nazwa, "XADD", stream, *_PROBE_PAYLOAD)


def _read_probe(user: UzytkownikValkey, stream: str) -> tuple[str, ...]:
    return ("ACL", "DRYRUN", user.nazwa, "XREADGROUP", "GROUP", "g", "c", "STREAMS", stream, ">")


def _expected_probes(
    users: list[UzytkownikValkey], event_registry: dict[str, Any]
) -> list[tuple[tuple[str, ...], bool, str]]:
    """Polecenia próbne, czy mają przejść i opis na wypadek różnicy."""
    owners = sorted(stream_owners(event_registry))
    probes = []
    for user in users:
        access = component_access(event_registry, user.skladnik)
        for prefix in PREFIKS_KLUCZY.values():
            for owner in owners:
                stream = f"{STREAM_PREFIX}{owner}"
                allowed_write = prefix == PREFIKS_KLUCZY[user.srodowisko] and access.publish == (
                    stream
                )
                allowed_read = prefix == PREFIKS_KLUCZY[user.srodowisko] and stream in access.read
                for build, allowed, kind in (
                    (_write_probe, allowed_write, "XADD"),
                    (_read_probe, allowed_read, "XREADGROUP"),
                ):
                    label = f"{user.nazwa}: {kind} {prefix}{stream}"
                    probes.append((build(user, f"{prefix}{stream}"), allowed, label))
    return probes


def check_permissions(
    socket: str,
    admin_password: str,
    components: list[dict[str, Any]],
    event_registry: dict[str, Any],
    instance: str,
    environment: str | None,
) -> list[str]:
    users = [
        u
        for u in uzytkownicy(components, INSTANCES[instance])
        if environment is None or u.srodowisko == environment
    ]
    probes = _expected_probes(users, event_registry)
    answers = jako_uzytkownik(
        socket, UZYTKOWNIK_ADMINISTRATORA, admin_password, [p[0] for p in probes]
    )
    if len(answers) != len(probes):
        return [f"{socket}: administrator szyny nie został uwierzytelniony"]
    problems = []
    for (_, allowed, label), answer in zip(probes, answers, strict=True):
        if isinstance(answer, BladOdpowiedzi) or (answer == "OK") != allowed:
            problems.append(
                f"{label}: {'odmowa' if allowed else 'dozwolone'}, oczekiwano odwrotnie"
            )
    return problems


def check_event_bus(
    root: Path,
    instance: str,
    acl_file: Path | None = None,
    socket: str | None = None,
    environment: str | None = None,
) -> list[str]:
    """Funkcja zwraca wszystkie problemy kontroli; z ``socket`` także prawa gniazda, ustawienia i
    uprawnienia."""
    components = wczytaj_rejestr()
    event_registry = load_event_registry()
    problems = check_file(
        czytaj(acl_file or acl_path(root, instance)), components, event_registry, instance
    )
    if socket is None:
        return problems
    problems += kontrola_gniazda(socket)
    password = admin_password_path(root, instance).read_text(encoding="utf-8").strip()
    problems += check_settings(socket, password, instance)
    return problems + check_permissions(
        socket, password, components, event_registry, instance, environment
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=f"Kontrola „{CHECK_NAME}”.")
    parser.add_argument("--environment", choices=sorted(ENVIRONMENTS), required=True)
    parser.add_argument("--root", type=Path, default=KORZEN_SRODOWISK, help=argparse.SUPPRESS)
    parser.add_argument("--socket", help="gniazdo instancji (domyślnie z układu serwera)")
    args = parser.parse_args(argv)
    instance, environment = ENVIRONMENTS[args.environment]
    try:
        problems = check_event_bus(
            args.root, instance, None, args.socket or socket_path(instance), environment
        )
    except (BladSzablonu, OSError, ConnectionError) as error:
        print(f"BŁĄD {error}", file=sys.stderr)
        return 2
    for problem in problems:
        print(f"BŁĄD {problem}")
    print("NIEZGODNE" if problems else "OK")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
