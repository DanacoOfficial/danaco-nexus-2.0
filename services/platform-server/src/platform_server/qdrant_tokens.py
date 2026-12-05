# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/platform-server/src/platform_server/qdrant_tokens.py
# Responsibility:   Implements qdrant_tokens.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Klucz administratora i tokeny JWT Qdranta składnika `memory` (platform.md 5.1.1, 5.5).

Qdrant 1.19 sprawdza token JWT podpisany kluczem administratora instancji. Token wymienia kolekcje
z nazwy: wzorce nazw nie działają, a dostęp `rw` do kolekcji nie pozwala jej założyć. Dlatego token
obejmuje kolekcje, które już istnieją na instancji z prefiksem środowiska, oraz nazwy podane wprost.
"""

from __future__ import annotations

import base64
import hashlib
import hmac
import json
import re
import secrets
import time
from collections.abc import Iterable
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from .qdrant_client import QdrantError, list_collections
from .secrets_manifest import OKRES_QDRANT_DNI, katalog_wspolny, znajdz
from .secrets_write import BladSekretu, sprawdz_wartosc, zapisz_sekret

COMPONENT_FILE = "qdrant-token"
ADMIN_KEY_NAME = "qdrant-api-key"
# Stała określa okres rotacji z zapasem na wymianę tokenu w składniku przed wygaśnięciem starego.
EXPIRY_MARGIN_DAYS = 14
COLLECTION_ACCESS = "rw"
SECONDS_PER_DAY = 86400
_COLLECTION_NAME = re.compile(r"[A-Za-z0-9_-]{1,255}")


@dataclass(frozen=True)
class Instance:
    name: str
    port: int
    environments: tuple[str, ...]


INSTANCES = {
    "production": Instance("production", 6355, ("produkcja",)),
    "staging": Instance("staging", 6345, ("test", "przedsionek")),
}
# Słownik mapuje środowisko na człon nazwy kolekcji: `<człon>_<id kodu>_…` (platform.md 5.1.1).
COLLECTION_PREFIX = {"produkcja": "nexus", "test": "test", "przedsionek": "staging"}


def instance_of(environment: str) -> Instance:
    for instance in INSTANCES.values():
        if environment in instance.environments:
            return instance
    raise BladSekretu(f"nieznane środowisko: {environment}")


def collection_prefix(environment: str, component: str) -> str:
    return f"{COLLECTION_PREFIX[environment]}_{component}_"


def components_with_qdrant(registry: Iterable[dict[str, Any]]) -> list[str]:
    """Funkcja zwraca identyfikatory składników z tokenem Qdranta w rejestrze (dziś wyłącznie
    `memory`)."""
    return [s["id_kodu"] for s in registry if "qdrant" in s and COMPONENT_FILE in s["sekrety"]]


def admin_key_path(root: Path, instance: str) -> Path:
    """Funkcja zwraca ścieżkę klucza administratora w katalogu sekretów instancji wspólnej (jak
    `valkey-admin`)."""
    return katalog_wspolny(root, instance) / ADMIN_KEY_NAME


def read_admin_key(path: Path) -> str:
    try:
        key = path.read_text(encoding="utf-8").strip()
    except OSError as error:
        raise BladSekretu(f"klucz administratora Qdranta nie do odczytu: {error}") from error
    if not key:
        raise BladSekretu(f"{path}: klucz administratora jest pusty")
    return key


def create_admin_key(path: Path) -> None:
    """Zakłada klucz administratora instancji; istniejącego nie zastępuje (zmiana unieważnia
    tokeny)."""
    if path.exists():
        raise BladSekretu(f"{path} już istnieje")
    zapisz_sekret(path, sprawdz_wartosc(path.name, secrets.token_urlsafe(48)), "root")


def _b64(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def _json(content: dict[str, Any]) -> bytes:
    return json.dumps(content, separators=(",", ":"), sort_keys=True).encode("utf-8")


def build_jwt(admin_key: str, collections: Iterable[str], expires: int) -> str:
    """Funkcja tworzy JWT HS256 z dostępem `rw` do wymienionych kolekcji i terminem ważności
    (sekundy Uniksa)."""
    claims = {
        "access": [{"collection": name, "access": COLLECTION_ACCESS} for name in collections],
        "exp": expires,
    }
    header = _b64(_json({"alg": "HS256", "typ": "JWT"}))
    data = f"{header}.{_b64(_json(claims))}"
    signature = hmac.new(admin_key.encode("utf-8"), data.encode("ascii"), hashlib.sha256).digest()
    return f"{data}.{_b64(signature)}"


def jwt_claims(token: str) -> dict[str, Any]:
    """Funkcja zwraca treść tokenu bez sprawdzania podpisu (do kontroli zakresu i terminu)."""
    parts = token.strip().split(".")
    if len(parts) != 3:
        raise BladSekretu("token nie ma trzech części JWT")
    try:
        raw = base64.urlsafe_b64decode(parts[1] + "=" * (-len(parts[1]) % 4))
        claims = json.loads(raw)
    except ValueError as error:
        raise BladSekretu("treść tokenu nie jest poprawnym JSON") from error
    if not isinstance(claims, dict):
        raise BladSekretu("treść tokenu nie jest obiektem")
    return claims


def token_collections(existing: Iterable[str], prefix: str, explicit: Iterable[str]) -> list[str]:
    """Istniejące kolekcje z prefiksem środowiska i nazwy podane wprost; obce prefiksy to błąd."""
    chosen = {name for name in existing if name.startswith(prefix)}
    for name in explicit:
        if not _COLLECTION_NAME.fullmatch(name) or not name.startswith(prefix):
            raise BladSekretu(f"kolekcja {name}: nazwa musi zaczynać się od {prefix}")
        chosen.add(name)
    if not chosen:
        raise BladSekretu(
            f"brak kolekcji z prefiksem {prefix}: podaj nazwy wprost (--collection), "
            "token nie pozwala założyć kolekcji"
        )
    return sorted(chosen)


def issue_token(
    registry: list[dict[str, Any]],
    root: Path,
    environment: str,
    component: str,
    explicit: Iterable[str] = (),
    port: int | None = None,
    key_file: Path | None = None,
    now: float | None = None,
) -> tuple[Path, list[str]]:
    """Wystawia token składnika w jego katalogu sekretów; zwraca ścieżkę i nazwy kolekcji."""
    if component not in components_with_qdrant(registry):
        raise BladSekretu(f"{component}: składnik nie ma tokenu Qdranta w rejestrze")
    secret = znajdz(registry, environment, component, COMPONENT_FILE)
    if secret is None:
        raise BladSekretu(f"{component}/{COMPONENT_FILE}: brak w manifeście sekretów")
    instance = instance_of(environment)
    key = read_admin_key(key_file or admin_key_path(root, instance.name))
    try:
        existing = list_collections(port or instance.port, key)
    except QdrantError as error:
        raise BladSekretu(str(error)) from error
    chosen = token_collections(existing, collection_prefix(environment, component), explicit)
    expires = int(time.time() if now is None else now)
    expires += (OKRES_QDRANT_DNI + EXPIRY_MARGIN_DAYS) * SECONDS_PER_DAY
    path = secret.sciezka(root)
    token = sprawdz_wartosc(COMPONENT_FILE, build_jwt(key, chosen, expires))
    zapisz_sekret(path, token, secret.wlasciciel)
    return path, chosen

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
