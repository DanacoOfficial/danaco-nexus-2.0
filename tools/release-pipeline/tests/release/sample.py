# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           tools/release-pipeline/tests/release/sample.py
# Responsibility:   Implements sample.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Poprawny manifest i jego odmiany do testów przyjęcia."""

from __future__ import annotations

import copy
from typing import Any

from nexus_releases.manifest import SCHEMA_URL

COMMIT = "9c0d11aa5e3f7c2b8d41a0e6f1c2d3e4f5a6b7c8"
VERSION = "20261118-142233-9c0d11aa"
SHA = "a" * 64

MANIFEST: dict[str, Any] = {
    "schema": SCHEMA_URL,
    "component": "chat",
    "repository": "danaco-nexus-2.0/nexus-chat",
    "layer": "free",
    "version": VERSION,
    "client_version": None,
    "commit": COMMIT,
    "kinds": ["service", "package"],
    "built_at": "2026-11-18T14:22:33Z",
    "source": {"ref": "refs/heads/main", "pull_request": None, "preview": False},
    "artifact": {"file": "artifact.tar.zst", "sha256": SHA, "size": 1024},
    "files_manifest_sha256": SHA,
    "sbom": {"file": "sbom.cdx.json", "sha256": SHA, "components": 3},
    "runtime": {"python": None, "node": None},
    "gate": {
        "report_sha256": SHA,
        "tests": {"collected": 10, "deselected": 0, "executed": 10, "failed": 0, "full_run": True},
        "osv": {"lockfiles": 0, "findings": 0, "ignored": []},
        "trivy": {"high": 0, "critical": 0},
        "gitleaks": {"findings": 0},
        "coverage": {"python": 93.5},
    },
    "contracts": {"provides": {"chat.api": "1.4.0"}, "requires": {}},
    "migrations": [],
    "rollback_floor": None,
    "smoke": {"health": "/health/ready", "login": False, "probes": [], "legacy_health": None},
    "web": None,
    "inputs": {},
    "content_only": None,
    "packages": [],
    "consumes": [],
    "registry_files": {"app_manifest": None, "extension_points": None, "extensions": None},
}


def sample_manifest(**changes: Any) -> dict[str, Any]:
    manifest = copy.deepcopy(MANIFEST)
    manifest.update(copy.deepcopy(changes))
    return manifest

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
