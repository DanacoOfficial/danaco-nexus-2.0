"""Ścieżki instancji szyny zdarzeń: plik ACL, hasło administratora i gniazdo."""

from __future__ import annotations

from pathlib import Path

from .system_settings import KATALOG_GNIAZD

ADMIN_ACCESS_FILE = "valkey-events-admin"
SOCKET_NAME = "valkey-events.sock"


def acl_path(root: Path, instance: str) -> Path:
    return root / instance / "shared" / "valkey-events" / "users.acl"


def admin_password_path(root: Path, instance: str) -> Path:
    return root / instance / "shared" / "secrets" / ADMIN_ACCESS_FILE


def socket_path(instance: str) -> str:
    return f"{KATALOG_GNIAZD}/{instance}/{SOCKET_NAME}"
