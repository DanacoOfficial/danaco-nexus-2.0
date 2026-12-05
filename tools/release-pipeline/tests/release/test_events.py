# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           tools/release-pipeline/tests/release/test_events.py
# Responsibility:   Implements test_events.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Dziennik zdarzeń zgodny z kontraktami platformy."""

from __future__ import annotations

import json
import re
import stat
from pathlib import Path

import jsonschema

from nexus_releases.events import ReleaseLog, uuid7

ROOT = Path(__file__).resolve().parents[4]


def test_uuid7_matches_envelope_pattern() -> None:
    schema = json.loads((ROOT / "contracts/schemas/events/envelope.schema.json").read_text())
    pattern = schema["properties"]["id"]["pattern"]
    identifiers = {uuid7() for _ in range(50)}
    assert len(identifiers) == 50
    assert all(re.fullmatch(pattern, identifier) for identifier in identifiers)
    assert uuid7(1_700_000_000_000)[:13] == "018bcfe5-6800"


def test_events_match_platform_contracts(tmp_path: Path) -> None:
    log = ReleaseLog(tmp_path)
    accepted = log.event(
        "platform.release.accepted",
        {
            "component": "identity",
            "version": "20261118-142233-9c0d11aa",
            "commit": "9c0d11aa5e3f7c2b8d41a0e6f1c2d3e4f5a6b7c8",
            "pull_request": 41,
            "artifact_sha256": "a" * 64,
        },
    )
    rejected = log.event(
        "platform.release.rejected", {"component": "identity", "run_id": "x", "reason": "r"}
    )
    envelope = json.loads((ROOT / "contracts/schemas/events/envelope.schema.json").read_text())
    for event in (accepted, rejected):
        schema = json.loads((ROOT / f"contracts/schemas/events/{event['type']}.v1.json").read_text())
        jsonschema.validate(event, envelope)
        jsonschema.validate(event, {k: v for k, v in schema.items() if k != "allOf"})
    log.operation("accept", component="identity")
    lines = (tmp_path / "events.jsonl").read_text().splitlines()
    assert len(lines) == 2
    assert stat.S_IMODE((tmp_path / "events.jsonl").stat().st_mode) == 0o640
    assert json.loads((tmp_path / "operations.jsonl").read_text())["operation"] == "accept"

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
