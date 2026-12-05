# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/billing-api/tests/unit/test_webhook_secret_rotation.py
# Responsibility:   Implements test_webhook_secret_rotation.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Okres nakładania sekretów webhooka: poprzedni akceptowany, po `usun` odrzucany."""

from pathlib import Path

import pytest

from nexus_billing.config import Settings
from nexus_billing.stripe.settings import StripeSettings
from nexus_billing.stripe.signature import SignatureError, sign_payload, verify_signature

KEY = "rk_test_" + "k" * 24
OLD = "whsec_" + "o" * 24
NEW = "whsec_" + "n" * 24
PAYLOAD = b'{"id": "evt_1"}'
NOW = 1_800_000_000


def webhook_secrets(directory: Path) -> tuple[str, ...]:
    env = {
        "DANACO_NEXUS_2_BILLING_ENVIRONMENT": "test",
        "DANACO_NEXUS_2_BILLING_OIDC_ISSUER": "https://identity.example",
        "DANACO_NEXUS_2_BILLING_JWKS_URL": "https://identity.example/jwks",
        "DANACO_NEXUS_2_BILLING_STRIPE_API_VERSION": "2025-09-30.clover",
        "DANACO_NEXUS_2_BILLING_HTTP_PORT": "9237",
        "DANACO_NEXUS_2_BILLING_INTERNAL_PORT": "9238",
        "PGHOST": "/run/postgres",
        "PGDATABASE": "nexus_billing_test",
        "PGUSER": "nexus_billing_test_app",
        "CREDENTIALS_DIRECTORY": str(directory),
    }
    settings = StripeSettings.from_environment(Settings.from_environment(env), env, webhooks=True)
    return settings.webhook_secrets


def store(directory: Path, current: str, previous: str | None) -> None:
    (directory / "stripe-secret-key").write_text(KEY)
    (directory / "stripe-webhook-secret").write_text(current)
    if previous is not None:
        (directory / "stripe-webhook-secret-previous").write_text(previous)


def signed_with(secret: str) -> str:
    return sign_payload(PAYLOAD, secret, timestamp=NOW)


def test_signature_made_with_previous_secret_is_accepted_during_rotation(tmp_path: Path) -> None:
    store(tmp_path, NEW, OLD)
    verify_signature(PAYLOAD, signed_with(OLD), webhook_secrets(tmp_path), now=NOW)
    verify_signature(PAYLOAD, signed_with(NEW), webhook_secrets(tmp_path), now=NOW)


def test_signature_made_with_previous_secret_is_rejected_after_usun(tmp_path: Path) -> None:
    store(tmp_path, NEW, NEW)
    with pytest.raises(SignatureError):
        verify_signature(PAYLOAD, signed_with(OLD), webhook_secrets(tmp_path), now=NOW)
    verify_signature(PAYLOAD, signed_with(NEW), webhook_secrets(tmp_path), now=NOW)


def test_missing_previous_secret_file_does_not_stop_the_service(tmp_path: Path) -> None:
    store(tmp_path, NEW, None)
    assert webhook_secrets(tmp_path) == (NEW,)

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
