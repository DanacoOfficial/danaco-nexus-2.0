# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/billing-api/tests/unit/test_stripe_settings.py
# Responsibility:   Implements test_stripe_settings.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Ustawienia Stripe: wersja API, tryb klucza względem środowiska, sekrety webhooka, kod 78 przy starcie."""

from pathlib import Path

import pytest

from nexus_billing import serve
from nexus_billing.config import ConfigError, Settings
from nexus_billing.stripe.settings import StripeSettings

LIVE_KEY = "rk_live_" + "a" * 24
TEST_KEY = "rk_test_" + "b" * 24
SECRET = "whsec_" + "c" * 24
PREVIOUS = "whsec_" + "d" * 24
VERSION = "2025-09-30.clover"


def environment(tmp_path: Path, name: str, **extra: str) -> dict[str, str]:
    return {
        "DANACO_NEXUS_2_BILLING_ENVIRONMENT": name,
        "DANACO_NEXUS_2_BILLING_OIDC_ISSUER": "https://identity.example",
        "DANACO_NEXUS_2_BILLING_JWKS_URL": "https://identity.example/jwks",
        "DANACO_NEXUS_2_BILLING_STRIPE_API_VERSION": VERSION,
        "DANACO_NEXUS_2_BILLING_HTTP_PORT": "9230",
        "DANACO_NEXUS_2_BILLING_INTERNAL_PORT": "9231",
        "DANACO_NEXUS_2_BILLING_WEBHOOKS_PORT": "9232",
        "PGHOST": "/run/postgres",
        "PGDATABASE": "nexus_billing",
        "PGUSER": "nexus_billing_app",
        "CREDENTIALS_DIRECTORY": str(tmp_path),
        **extra,
    }


def write(tmp_path: Path, **files: str) -> None:
    for name, value in files.items():
        (tmp_path / name.replace("_", "-")).write_text(value + "\n")


def load(tmp_path: Path, name: str, *, webhooks: bool = False, **extra: str) -> StripeSettings:
    env = environment(tmp_path, name, **extra)
    return StripeSettings.from_environment(Settings.from_environment(env), env, webhooks=webhooks)


def test_live_key_is_rejected_on_staging(tmp_path: Path) -> None:
    write(tmp_path, stripe_secret_key=LIVE_KEY)
    with pytest.raises(ConfigError, match="live"):
        load(tmp_path, "staging")


def test_live_key_is_accepted_on_test_environment(tmp_path: Path) -> None:
    write(tmp_path, stripe_secret_key=LIVE_KEY)
    assert load(tmp_path, "test").live_mode


def test_test_key_is_accepted_on_staging(tmp_path: Path) -> None:
    write(tmp_path, stripe_secret_key=TEST_KEY)
    assert not load(tmp_path, "staging").live_mode


def test_production_rejects_test_key_unless_allowed(tmp_path: Path) -> None:
    write(tmp_path, stripe_secret_key=TEST_KEY)
    with pytest.raises(ConfigError, match="ALLOW_TEST_KEY"):
        load(tmp_path, "production")
    assert load(tmp_path, "production", DANACO_NEXUS_2_BILLING_ALLOW_TEST_KEY="1")


def test_missing_api_version_is_an_error(tmp_path: Path) -> None:
    write(tmp_path, stripe_secret_key=TEST_KEY)
    env = environment(tmp_path, "test")
    del env["DANACO_NEXUS_2_BILLING_STRIPE_API_VERSION"]
    with pytest.raises(ConfigError, match="STRIPE_API_VERSION"):
        StripeSettings.from_environment(Settings.from_environment(env), env, webhooks=False)


def test_missing_or_malformed_key_does_not_leak_value(tmp_path: Path) -> None:
    with pytest.raises(ConfigError, match="stripe-secret-key"):
        load(tmp_path, "test")
    write(tmp_path, stripe_secret_key="sk_live_krotki")
    with pytest.raises(ConfigError) as caught:
        load(tmp_path, "test")
    assert "krotki" not in str(caught.value)


def test_webhook_secrets_list_has_current_then_previous(tmp_path: Path) -> None:
    write(tmp_path, stripe_secret_key=TEST_KEY, stripe_webhook_secret=SECRET)
    assert load(tmp_path, "test", webhooks=True).webhook_secrets == (SECRET,)
    write(tmp_path, stripe_webhook_secret_previous=PREVIOUS)
    assert load(tmp_path, "test", webhooks=True).webhook_secrets == (SECRET, PREVIOUS)


def test_webhooks_role_requires_webhook_secret(tmp_path: Path) -> None:
    write(tmp_path, stripe_secret_key=TEST_KEY)
    assert load(tmp_path, "test").webhook_secrets == ()
    with pytest.raises(ConfigError, match="stripe-webhook-secret"):
        load(tmp_path, "test", webhooks=True)


def test_timeout_must_be_positive_number(tmp_path: Path) -> None:
    write(tmp_path, stripe_secret_key=TEST_KEY)
    assert load(tmp_path, "test", DANACO_NEXUS_2_BILLING_STRIPE_TIMEOUT_S="7.5").timeout_s == 7.5
    with pytest.raises(ConfigError, match="TIMEOUT"):
        load(tmp_path, "test", DANACO_NEXUS_2_BILLING_STRIPE_TIMEOUT_S="0")


def test_secrets_do_not_appear_in_repr(tmp_path: Path) -> None:
    write(tmp_path, stripe_secret_key=TEST_KEY, stripe_webhook_secret=SECRET)
    assert TEST_KEY not in repr(load(tmp_path, "test", webhooks=True))


@pytest.mark.parametrize(
    ("name", "key", "removed"),
    [("staging", LIVE_KEY, ""), ("test", TEST_KEY, "DANACO_NEXUS_2_BILLING_STRIPE_API_VERSION")],
)
def test_startup_exits_with_code_78(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, name: str, key: str, removed: str
) -> None:
    write(tmp_path, stripe_secret_key=key)
    env = environment(tmp_path, name)
    env.pop(removed, None)
    monkeypatch.setattr("os.environ", env)
    with pytest.raises(SystemExit) as caught:
        serve.main(["api"])
    assert caught.value.code == 78

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
