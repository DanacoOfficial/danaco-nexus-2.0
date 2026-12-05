# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/billing-api/src/nexus_billing/stripe/settings.py
# Responsibility:   Implements settings.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Ustawienia połączenia ze Stripe: wersja API, klucz, sekrety webhooka i zgodność trybu klucza."""

from __future__ import annotations

import re
from collections.abc import Mapping
from dataclasses import dataclass, field

from nexus_billing.config import PREFIX, ConfigError, Settings

API_URL = "https://api.stripe.com/v1"
DEFAULT_TIMEOUT_S = 20.0
KEY_FILE = "stripe-secret-key"
CURRENT_WEBHOOK_FILE = "stripe-webhook-secret"
PREVIOUS_WEBHOOK_FILE = "stripe-webhook-secret-previous"
KEY_PATTERN = re.compile(r"^(sk|rk)_(live|test)_[A-Za-z0-9]{16,}$")
WEBHOOK_SECRET_PATTERN = re.compile(r"^whsec_[A-Za-z0-9]{16,}$")


@dataclass(frozen=True)
class StripeSettings:
    api_version: str
    secret_key: str = field(repr=False)
    webhook_secrets: tuple[str, ...] = field(repr=False)
    timeout_s: float = DEFAULT_TIMEOUT_S
    api_url: str = API_URL

    @property
    def live_mode(self) -> bool:
        return "_live_" in self.secret_key

    @classmethod
    def from_environment(
        cls, settings: Settings, env: Mapping[str, str], *, webhooks: bool
    ) -> StripeSettings:
        """Wczytuje i sprawdza ustawienia; `webhooks=True` wymaga też sekretu podpisu webhooka."""
        version = env.get(PREFIX + "STRIPE_API_VERSION")
        if not version:
            raise ConfigError(f"Brak ustawienia {PREFIX}STRIPE_API_VERSION.")
        key = _read_secret(settings, KEY_FILE, KEY_PATTERN)
        check_key_mode(key, settings.environment, env.get(PREFIX + "ALLOW_TEST_KEY") == "1")
        secrets: tuple[str, ...] = ()
        if webhooks:
            current = _read_secret(settings, CURRENT_WEBHOOK_FILE, WEBHOOK_SECRET_PATTERN)
            previous = _read_secret(
                settings, PREVIOUS_WEBHOOK_FILE, WEBHOOK_SECRET_PATTERN, optional=True
            )
            secrets = (current, previous) if previous else (current,)
        return cls(version, key, secrets, _timeout(env))


def check_key_mode(key: str, environment: str, allow_test_key: bool) -> None:
    """Przedsionek odrzuca klucz `live`; produkcja odrzuca klucz `test` bez zgody w ustawieniach."""
    if environment == "staging" and "_live_" in key:
        raise ConfigError("Przedsionek nie przyjmuje klucza Stripe w trybie live.")
    if environment == "production" and "_test_" in key and not allow_test_key:
        raise ConfigError(
            f"Produkcja nie przyjmuje klucza Stripe w trybie testowym bez {PREFIX}ALLOW_TEST_KEY=1."
        )


def _read_secret(
    settings: Settings, name: str, pattern: re.Pattern[str], *, optional: bool = False
) -> str:
    path = settings.secret_path(name)
    if path is None or not path.is_file():
        if optional:
            return ""
        raise ConfigError(f"Brak sekretu {name} w katalogu poświadczeń.")
    value = path.read_text(encoding="utf-8").strip()
    if not pattern.fullmatch(value):
        raise ConfigError(f"Sekret {name} ma niepoprawny format.")
    return value


def _timeout(env: Mapping[str, str]) -> float:
    raw = env.get(PREFIX + "STRIPE_TIMEOUT_S")
    if raw is None:
        return DEFAULT_TIMEOUT_S
    try:
        value = float(raw)
    except ValueError:
        value = 0.0
    if value <= 0:
        raise ConfigError(f"{PREFIX}STRIPE_TIMEOUT_S musi być liczbą dodatnią.")
    return value

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
