# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
"""Odczyt ustawień z zmiennych środowiska."""

import pytest

from nexus_billing.config import ConfigError, Settings

BASE = {
    "NEXUS_BILLING_ENVIRONMENT": "staging",
    "NEXUS_BILLING_OIDC_ISSUER": "https://identity.example",
    "NEXUS_BILLING_JWKS_URL": "https://identity.example/jwks",
    "PGHOST": "/run/postgres",
    "PGPORT": "5434",
    "PGDATABASE": "nexus_billing_staging",
    "PGUSER": "nexus_billing_staging_app",
}


def test_settings_build_socket_url_from_libpq_variables() -> None:
    settings = Settings.from_environment({**BASE, "CREDENTIALS_DIRECTORY": "/run/credentials/x"})
    assert settings.environment == "staging"
    assert settings.database_url.drivername == "postgresql+asyncpg"
    assert settings.database_url.query == {"host": "/run/postgres"}
    assert settings.database_url.port == 5434
    assert str(settings.secret_path("service-key.pem")) == "/run/credentials/x/service-key.pem"
    assert settings.required_secrets == ("service-key.pem",)


@pytest.mark.parametrize("name", ["NEXUS_BILLING_ENVIRONMENT", "NEXUS_BILLING_JWKS_URL", "PGHOST"])
def test_missing_setting_is_reported_by_name(name: str) -> None:
    env = {key: value for key, value in BASE.items() if key != name}
    with pytest.raises(ConfigError, match=name):
        Settings.from_environment(env)


def test_unknown_environment_is_rejected() -> None:
    with pytest.raises(ConfigError, match="ENVIRONMENT"):
        Settings.from_environment({**BASE, "NEXUS_BILLING_ENVIRONMENT": "produkcja"})


def test_secret_path_is_none_without_credentials_directory() -> None:
    assert Settings.from_environment(BASE).secret_path("service-key.pem") is None
