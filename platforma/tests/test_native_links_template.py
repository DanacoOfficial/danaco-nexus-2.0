# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
"""Szablon Caddy z plikami powiązania aplikacji natywnych z domeną wystawcy."""

from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path

import pytest

from paths import KORZEN
from services import configs
from services.errors import BladSzablonu

TEMPLATE = KORZEN / "deploy" / "caddy" / "native-links.caddy.template"
PLAY_FINGERPRINT = ":".join(["AA"] * 32)
FULL_APK_FINGERPRINT = ":".join(["BB"] * 32)
VALUES = {
    "ANDROID_PACKAGE": "pl.danaco.nexus",
    "ANDROID_PLAY_CERT_SHA256": PLAY_FINGERPRINT,
    "ANDROID_FULL_APK_CERT_SHA256": FULL_APK_FINGERPRINT,
    "IOS_TEAM_ID": "ABCDE12345",
    "IOS_BUNDLE_ID": "pl.danaco.nexus",
}


def rendered() -> str:
    return configs.renderuj(TEMPLATE.read_text(encoding="utf-8"), VALUES)


def served_documents(tmp_path: Path) -> dict[str, dict]:
    """Odpowiedzi, jakie Caddy zwróci dla ścieżek `.well-known`, odczytane z konfiguracji `caddy adapt`."""
    snippet = tmp_path / "native-links.caddy"
    snippet.write_text(rendered(), encoding="utf-8")
    caddyfile = tmp_path / "Caddyfile"
    caddyfile.write_text(
        f"{{\n\tadmin off\n\tauto_https off\n}}\nhttp://:18940 {{\n\timport {snippet}\n}}\n",
        encoding="utf-8",
    )
    adapted = subprocess.run(
        [shutil.which("caddy") or "caddy", "adapt", "--config", str(caddyfile)],
        capture_output=True,
        text=True,
        check=True,
    )
    routes = json.loads(adapted.stdout)["apps"]["http"]["servers"]["srv0"]["routes"]
    documents = {}
    for route in routes:
        path = route["match"][0]["path"][0]
        steps = route["handle"][0]["routes"][0]["handle"]
        headers = {
            k: v[0]
            for s in steps
            if s["handler"] == "headers"
            for k, v in s["response"]["set"].items()
        }
        response = next(s for s in steps if s["handler"] == "static_response")
        documents[path] = {
            "status": response["status_code"],
            "headers": headers,
            "body": json.loads(response["body"]),
        }
    return documents


def test_assetlinks_names_package_and_both_signing_keys():
    document = json.loads(rendered().split("respond `")[1].split("` 200")[0])
    target = document[0]["target"]
    assert target["package_name"] == "pl.danaco.nexus"
    assert target["sha256_cert_fingerprints"] == [PLAY_FINGERPRINT, FULL_APK_FINGERPRINT]


def test_template_without_a_value_does_not_render():
    incomplete = {
        name: value for name, value in VALUES.items() if name != "ANDROID_PLAY_CERT_SHA256"
    }
    with pytest.raises(BladSzablonu, match="ANDROID_PLAY_CERT_SHA256"):
        configs.renderuj(TEMPLATE.read_text(encoding="utf-8"), incomplete)


@pytest.mark.skipif(shutil.which("caddy") is None, reason="brak programu caddy")
def test_caddy_serves_both_files_as_json_with_status_200(tmp_path):
    documents = served_documents(tmp_path)
    assert set(documents) == {
        "/.well-known/assetlinks.json",
        "/.well-known/apple-app-site-association",
    }
    for served in documents.values():
        assert served["status"] == 200
        assert served["headers"]["Content-Type"] == "application/json"
    association = documents["/.well-known/apple-app-site-association"]["body"]
    detail = association["applinks"]["details"][0]
    assert detail["appIDs"] == ["ABCDE12345.pl.danaco.nexus"]
    assert detail["components"] == [{"/": "/oauth/native/callback"}]
