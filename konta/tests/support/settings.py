"""Ustawienia procesu dla testów, bez odczytu środowiska."""

from nexus_identity.config import Role, Settings


def make_settings(role: Role = Role.API) -> Settings:
    return Settings(
        role=role,
        environment="test",
        http_port=9217,
        internal_port=9218,
        database_conninfo="",
        valkey_url="valkey://127.0.0.1:1/0",
        valkey_password=None,
        log_level="WARNING",
        health_refresh_seconds=10,
        version="0.1.0",
    )
