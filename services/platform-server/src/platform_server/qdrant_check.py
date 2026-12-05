# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/platform-server/src/platform_server/qdrant_check.py
# Responsibility:   Implements qdrant_check.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Kontrola `qdrant`: instancja odrzuca żądania bez klucza, a token składnika nie sięga poza
środowisko.

Qdrant 1.19 odpowiada 401 na żądanie bez klucza albo z błędnym kluczem zwykłym, a na token JWT
z obcym podpisem i na kolekcję spoza tokenu odmawia dostępu (401 albo 403). Odrzucenie tokenu to
więc
401 albo 403, a kolekcja spoza tokenu musi dostać 403.
"""

from __future__ import annotations

import stat
import time
from collections.abc import Iterable, Iterator
from pathlib import Path
from typing import Any

from .qdrant_client import QdrantError, list_collections, request
from .qdrant_tokens import (
    COLLECTION_ACCESS,
    COLLECTION_PREFIX,
    COMPONENT_FILE,
    EXPIRY_MARGIN_DAYS,
    INSTANCES,
    SECONDS_PER_DAY,
    Instance,
    admin_key_path,
    collection_prefix,
    components_with_qdrant,
    jwt_claims,
    read_admin_key,
)
from .secrets_check import Wynik
from .secrets_manifest import znajdz
from .secrets_write import TRYB_PLIKU, BladSekretu

STATUS_UNAUTHENTICATED = 401
STATUS_FORBIDDEN = 403
REJECTED = (STATUS_UNAUTHENTICATED, STATUS_FORBIDDEN)
# Odpowiedzi, po których wiadomo, że token przeszedł uwierzytelnienie (kolekcja może jeszcze nie
# istnieć).
TOKEN_ACCEPTED = (200, 404)
FOREIGN_PROBE = "access_check"
ALLOWED_ACCESS = ("r", COLLECTION_ACCESS)


def _ok(message: str) -> Wynik:
    return Wynik("ok", message)


def _error(message: str) -> Wynik:
    return Wynik("blad", message)


def _warning(message: str) -> Wynik:
    return Wynik("ostrzezenie", message)


def _admin_key(path: Path, label: str) -> tuple[str | None, list[Wynik]]:
    try:
        key = read_admin_key(path)
        mode = stat.S_IMODE(path.stat().st_mode)
    except (BladSekretu, OSError) as error:
        return None, [_error(f"{label}: {error}")]
    if mode != TRYB_PLIKU:
        return key, [_error(f"{label}: klucz administratora ma prawa {mode:04o}, wymagane 0600")]
    return key, []


def _token_scope(claims: dict[str, Any], prefix: str, label: str) -> tuple[list[str], list[Wynik]]:
    """Funkcja zwraca kolekcje tokenu i ustalenia o jego zakresie: tylko kolekcje z prefiksem
    środowiska, `r` albo
    `rw`."""
    entries = claims.get("access")
    if not isinstance(entries, list) or not entries:
        return [], [_error(f"{label}: token nie wymienia kolekcji (dostęp globalny albo pusty)")]
    own: list[str] = []
    results: list[Wynik] = []
    for entry in entries:
        name = entry.get("collection") if isinstance(entry, dict) else None
        if not isinstance(name, str) or not name.startswith(prefix):
            results.append(_error(f"{label}: token sięga poza prefiks {prefix}: {entry}"))
        elif entry.get("access") not in ALLOWED_ACCESS:
            results.append(_error(f"{label}: kolekcja {name} z dostępem {entry.get('access')}"))
        else:
            own.append(name)
    return own, results


def _token_expiry(claims: dict[str, Any], label: str, now: float) -> Iterator[Wynik]:
    expires = claims.get("exp")
    if not isinstance(expires, int | float):
        yield _warning(f"{label}: token bez terminu ważności")
        return
    days_left = (expires - now) / SECONDS_PER_DAY
    if days_left <= 0:
        yield _error(f"{label}: token wygasł")
    elif days_left < EXPIRY_MARGIN_DAYS:
        yield _warning(f"{label}: token wygasa za {int(days_left)} dni")


def _foreign_collections(port: int, key: str, component: str, environment: str) -> list[str]:
    """Funkcja zwraca kolekcje spoza środowiska: istniejące na instancji i sondy z prefiksami
    pozostałych środowisk."""
    prefix = collection_prefix(environment, component)
    probes = {
        f"{collection_prefix(other, component)}{FOREIGN_PROBE}"
        for other in COLLECTION_PREFIX
        if other != environment
    }
    existing = {name for name in list_collections(port, key) if not name.startswith(prefix)}
    return sorted(probes | existing)


def _token_access(
    port: int, token: str, own: list[str], foreign: list[str], label: str
) -> Iterator[Wynik]:
    rejected = [
        name
        for name in own
        if request(port, f"/collections/{name}", token)[0] not in TOKEN_ACCEPTED
    ]
    if rejected:
        yield _error(
            f"{label}: token odrzucony na własnych kolekcjach {rejected}; wystaw go ponownie"
        )
        return
    reachable = [
        name
        for name in foreign
        if request(port, f"/collections/{name}", token)[0] != STATUS_FORBIDDEN
    ]
    if reachable:
        yield _error(f"{label}: token sięga kolekcji innych środowisk: {reachable}")
        return
    yield _ok(
        f"{label}: token przyjęty na {len(own)} własnych kolekcjach, "
        f"HTTP 403 na {len(foreign)} obcych"
    )


def _other_instances(
    instance: Instance, ports: dict[str, int], token: str, label: str
) -> Iterator[Wynik]:
    for other in INSTANCES.values():
        if other.name == instance.name:
            continue
        try:
            status = request(ports[other.name], "/collections", token)[0]
        except QdrantError as error:
            yield _warning(f"{label}: nie sprawdzono instancji {other.name}: {error}")
            continue
        if status in REJECTED:
            yield _ok(f"{label}: instancja {other.name} odrzuca token (HTTP {status})")
        else:
            yield _error(f"{label}: instancja {other.name} przyjmuje token (HTTP {status})")


def _check_token(
    instance: Instance,
    environment: str,
    component: str,
    path: Path,
    key: str,
    ports: dict[str, int],
    now: float,
) -> list[Wynik]:
    label = f"qdrant {instance.name} {environment}/{component}"
    try:
        token = path.read_text(encoding="utf-8").strip()
        claims = jwt_claims(token)
    except (OSError, BladSekretu) as error:
        return [_error(f"{label}: token nie do odczytu: {error}")]
    own, results = _token_scope(claims, collection_prefix(environment, component), label)
    results.extend(_token_expiry(claims, label, now))
    if any(result.poziom == "blad" for result in results):
        return results
    port = ports[instance.name]
    try:
        foreign = _foreign_collections(port, key, component, environment)
        results.extend(_token_access(port, token, own, foreign, label))
        results.extend(_other_instances(instance, ports, token, label))
    except QdrantError as error:
        results.append(_error(f"{label}: {error}"))
    return results


def _check_instance_access(
    instance: Instance, port: int, key_file: Path
) -> tuple[str | None, list[Wynik]]:
    """Funkcja sprawdza klucz administratora instancji: 401 bez klucza i 200 z kluczem."""
    label = f"qdrant {instance.name}"
    status = request(port, "/collections")[0]
    if status != STATUS_UNAUTHENTICATED:
        return None, [
            _error(f"{label}: /collections bez klucza odpowiada HTTP {status}, oczekiwano 401")
        ]
    results = [_ok(f"{label}: /collections bez klucza → HTTP 401")]
    key, findings = _admin_key(key_file, label)
    results.extend(findings)
    if key is None:
        return None, results
    status = request(port, "/collections", key)[0]
    if status != 200:
        return None, [
            *results,
            _error(f"{label}: /collections z kluczem API odpowiada HTTP {status}"),
        ]
    results.append(_ok(f"{label}: z kluczem API → HTTP 200"))
    return key, results


def _check_instance(
    instance: Instance,
    registry: list[dict[str, Any]],
    root: Path,
    ports: dict[str, int],
    key_files: dict[str, Path],
    now: float,
) -> list[Wynik]:
    label = f"qdrant {instance.name}"
    key_file = key_files.get(instance.name) or admin_key_path(root, instance.name)
    try:
        key, results = _check_instance_access(instance, ports[instance.name], key_file)
    except QdrantError as error:
        return [_error(f"{label}: {error}")]
    if key is None:
        return results
    for environment in instance.environments:
        for component in components_with_qdrant(registry):
            secret = znajdz(registry, environment, component, COMPONENT_FILE)
            path = secret.sciezka(root) if secret else None
            if path is None or not path.is_file():
                results.append(_warning(f"{label} {environment}/{component}: token nie wystawiony"))
                continue
            results.extend(_check_token(instance, environment, component, path, key, ports, now))
    return results


def check(
    registry: Iterable[dict[str, Any]],
    root: Path,
    instances: Iterable[str] | None = None,
    ports: dict[str, int] | None = None,
    key_files: dict[str, Path] | None = None,
    now: float | None = None,
) -> list[Wynik]:
    """Ustalenia kontroli instancji; `ok` to potwierdzenie, `ostrzezenie` i `blad` to odchylenia."""
    components = list(registry)
    selected = [INSTANCES[name] for name in (instances or INSTANCES)]
    all_ports = {name: instance.port for name, instance in INSTANCES.items()} | (ports or {})
    now = time.time() if now is None else now
    results: list[Wynik] = []
    for instance in selected:
        results.extend(_check_instance(instance, components, root, all_ports, key_files or {}, now))
    return results

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
