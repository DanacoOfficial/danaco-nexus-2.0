# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
"""Manifest `deploy/secrets.json` zgodny z jednostkami systemd i z kodem odczytu sekretów."""

import json
import re
from pathlib import Path

from nexus_billing.stripe.settings import KEY_PATTERN, WEBHOOK_SECRET_PATTERN

ROOT = Path(__file__).resolve().parents[2]
MANIFEST = json.loads((ROOT / "deploy" / "secrets.json").read_text(encoding="utf-8"))["secrets"]
UNITS = {
    "billing": ROOT / "deploy/systemd/danaco-nexus-billing.service.template",
    "billing-webhooks": ROOT / "deploy/systemd/danaco-nexus-billing-webhooks.service.template",
}
CREDENTIAL = re.compile(r"^LoadCredential=([^:]+):@SECRETS_DIR@/(.+)$", re.MULTILINE)
REQUIRED = re.compile(r"^Environment=NEXUS_BILLING_REQUIRED_SECRETS=(.+)$", re.MULTILINE)


def loaded(unit: str) -> dict[str, str]:
    """Identyfikator poświadczenia → nazwa pliku w katalogu sekretów."""
    return dict(CREDENTIAL.findall(UNITS[unit].read_text(encoding="utf-8")))


def test_every_loaded_credential_is_in_the_manifest_for_that_unit() -> None:
    by_file = {entry["name"]: entry for entry in MANIFEST}
    for unit in UNITS:
        for credential, file in loaded(unit).items():
            entry = by_file[file]
            assert unit in entry["units"]
            assert entry.get("credential", entry["name"]) == credential


def test_every_manifest_entry_is_loaded_by_the_units_it_names() -> None:
    for entry in MANIFEST:
        for unit in entry["units"]:
            assert entry["name"] in loaded(unit).values()


def test_required_secrets_are_loaded_and_previous_webhook_secret_is_optional() -> None:
    for unit, path in UNITS.items():
        required = REQUIRED.search(path.read_text(encoding="utf-8"))
        assert required is not None
        assert set(required.group(1).split(",")) <= set(loaded(unit))
        assert "stripe-webhook-secret-previous" not in required.group(1)
    assert "stripe-webhook-secret-previous" in loaded("billing-webhooks")


def test_patterns_in_manifest_equal_patterns_used_by_the_reader() -> None:
    patterns = {entry["name"]: entry.get("pattern") for entry in MANIFEST}
    assert patterns["stripe-secret-key"] == KEY_PATTERN.pattern
    assert patterns["stripe-webhook-secret"] == WEBHOOK_SECRET_PATTERN.pattern
    assert patterns["stripe-webhook-secret-previous"] == WEBHOOK_SECRET_PATTERN.pattern


def test_only_the_platform_writes_secret_files() -> None:
    """Regresja audytu nr 25: żadnego skryptu zapisu klucza i żadnego zapisu plików sekretów w kodzie."""
    assert not list((ROOT / "deploy").rglob("*.sh"))
    writes = re.compile(r"\.write_text\(|\.write_bytes\(|open\([^)]*[\"'][wax]")
    sources = {p: p.read_text("utf-8") for p in (ROOT / "apps").rglob("*.py")}
    offenders = [p for p, text in sources.items() if writes.search(text) and "secret" in text]
    assert offenders == []
