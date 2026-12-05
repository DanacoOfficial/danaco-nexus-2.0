# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/ai-media-core/tests/timeline/test_schema.py
# Responsibility:   Implements test_schema.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
import json
import subprocess
import sys
from pathlib import Path
from typing import Any

import pytest
from jsonschema import Draft202012Validator
from nexus_media.timeline import (
    SCHEMA_ID,
    SCHEMA_VERSION,
    Timeline,
    timeline_json_schema,
)

Document = dict[str, Any]

COMMITTED_SCHEMA = Path(__file__).parents[4] / "contracts" / "schemas" / "ai" / "media-timeline" / "timeline-1.json"


def mutate(path: tuple[str | int, ...], value: object) -> Any:
    def apply(document: Document) -> None:
        target: Any = document
        for key in path[:-1]:
            target = target[key]
        target[path[-1]] = value

    return apply


def remove(path: tuple[str | int, ...]) -> Any:
    def apply(document: Document) -> None:
        target: Any = document
        for key in path[:-1]:
            target = target[key]
        del target[path[-1]]

    return apply


SCHEMA_CASES = {
    "valid": lambda document: None,
    "version_missing": remove(("schema_version",)),
    "version_other": mutate(("schema_version",), 2),
    "fps_zero": mutate(("canvas", "fps"), 0),
    "width_huge": mutate(("canvas", "width"), 10000),
    "background_name": mutate(("canvas", "background"), "black"),
    "extra_field": mutate(("canvas", "depth"), 3),
    "track_kind_unknown": mutate(("tracks", 0, "kind"), "subtitle"),
    "item_id_blank": mutate(("items", 0, "id"), ""),
    "duration_zero": mutate(("items", 0, "duration_ms"), 0),
    "start_negative": mutate(("items", 0, "start_ms"), -1),
    "source_kind_unknown": mutate(("items", 0, "source"), {"kind": "url"}),
    "source_field_missing": mutate(("items", 0, "source"), {"kind": "clip"}),
    "text_blank": mutate(("items", 2, "source", "text"), ""),
    "camera_unknown": mutate(("items", 0, "effects", "camera"), "shake"),
    "transition_zero": mutate(("items", 1, "effects", "transition_in", "duration_ms"), 0),
    "duck_positive": mutate(("items", 3, "audio", "duck_under_voice_db"), 3),
    "gain_too_high": mutate(("items", 3, "audio", "gain_db"), 30),
}


def pydantic_accepts(document: Document) -> bool:
    try:
        Timeline.model_validate(document)
    except ValueError:
        return False
    return True


def test_committed_schema_matches_model() -> None:
    committed = json.loads(COMMITTED_SCHEMA.read_text(encoding="utf-8"))
    assert committed == timeline_json_schema()


def test_schema_declares_id_and_dialect() -> None:
    schema = timeline_json_schema()
    assert schema["$id"] == SCHEMA_ID
    assert schema["$schema"] == "https://json-schema.org/draft/2020-12/schema"


def test_schema_is_a_valid_json_schema() -> None:
    Draft202012Validator.check_schema(timeline_json_schema())


def test_schema_pins_schema_version() -> None:
    version = timeline_json_schema()["properties"]["schema_version"]
    assert version["const"] == SCHEMA_VERSION


@pytest.mark.parametrize("name", sorted(SCHEMA_CASES))
def test_json_schema_agrees_with_pydantic(name: str, document: Document) -> None:
    SCHEMA_CASES[name](document)
    validator = Draft202012Validator(timeline_json_schema())
    assert validator.is_valid(document) is pydantic_accepts(document)


def test_schema_cases_cover_both_outcomes(document: Document) -> None:
    outcomes = set()
    for apply in SCHEMA_CASES.values():
        candidate = json.loads(json.dumps(document))
        apply(candidate)
        outcomes.add(pydantic_accepts(candidate))
    assert outcomes == {True, False}


def test_export_command_writes_the_schema(tmp_path: Path) -> None:
    target = tmp_path / "timeline.json"
    subprocess.run(
        [sys.executable, "-m", "nexus_media.timeline.schema_export", str(target)], check=True
    )
    assert json.loads(target.read_text(encoding="utf-8")) == timeline_json_schema()


def test_export_command_requires_target() -> None:
    result = subprocess.run(
        [sys.executable, "-m", "nexus_media.timeline.schema_export"],
        check=False,
        capture_output=True,
    )
    assert result.returncode == 2

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
