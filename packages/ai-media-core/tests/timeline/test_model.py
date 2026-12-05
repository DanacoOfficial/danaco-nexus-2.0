# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/ai-media-core/tests/timeline/test_model.py
# Responsibility:   Implements test_model.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
from typing import Any

import pytest
from nexus_media.timeline import (
    SCHEMA_VERSION,
    CameraMove,
    ClipSource,
    LibraryItemSource,
    TemplateSource,
    TextSource,
    Timeline,
    VoiceLineSource,
)
from pydantic import ValidationError

Document = dict[str, Any]


def test_schema_version_is_one() -> None:
    assert SCHEMA_VERSION == 1


def test_valid_document_parses(document: Document) -> None:
    timeline = Timeline.model_validate(document)
    assert len(timeline.items) == 4
    assert timeline.canvas.fps == 30


def test_schema_version_is_required(document: Document) -> None:
    del document["schema_version"]
    with pytest.raises(ValidationError):
        Timeline.model_validate(document)


def test_other_schema_version_is_rejected(document: Document) -> None:
    document["schema_version"] = 2
    with pytest.raises(ValidationError):
        Timeline.model_validate(document)


def test_unknown_field_is_rejected(document: Document) -> None:
    document["items"][0]["colour"] = "red"
    with pytest.raises(ValidationError):
        Timeline.model_validate(document)


@pytest.mark.parametrize(
    ("field", "value"),
    [("width", 15), ("width", 7681), ("height", 15), ("fps", 0), ("fps", 121)],
)
def test_canvas_bounds(document: Document, field: str, value: int) -> None:
    document["canvas"][field] = value
    with pytest.raises(ValidationError):
        Timeline.model_validate(document)


@pytest.mark.parametrize("background", ["black", "#FFF", "#GGGGGG", "000000"])
def test_background_must_be_hex_color(document: Document, background: str) -> None:
    document["canvas"]["background"] = background
    with pytest.raises(ValidationError):
        Timeline.model_validate(document)


def test_background_defaults_to_black(document: Document) -> None:
    del document["canvas"]["background"]
    assert Timeline.model_validate(document).canvas.background == "#000000"


@pytest.mark.parametrize("identifier", ["", "a b", "-start", "a/b", "x" * 65])
def test_identifier_pattern(document: Document, identifier: str) -> None:
    document["items"][0]["id"] = identifier
    with pytest.raises(ValidationError):
        Timeline.model_validate(document)


def test_source_kind_selects_model(document: Document) -> None:
    sources = {item.id: item.source for item in Timeline.model_validate(document).items}
    assert isinstance(sources["shot-1"], ClipSource)
    assert isinstance(sources["caption-1"], TextSource)
    assert isinstance(sources["voice-1"], VoiceLineSource)


def test_template_and_library_sources(document: Document) -> None:
    document["items"][0]["source"] = {
        "kind": "template",
        "template_id": "campaign",
        "params": {"title": "Wiosna", "speed": 1.5, "loop": True},
    }
    document["items"][1]["source"] = {"kind": "library_item", "library_item_id": "music-7"}
    items = Timeline.model_validate(document).items
    assert isinstance(items[0].source, TemplateSource)
    assert isinstance(items[1].source, LibraryItemSource)


def test_template_params_accept_only_scalars(document: Document) -> None:
    document["items"][0]["source"] = {
        "kind": "template",
        "template_id": "campaign",
        "params": {"nested": {"a": 1}},
    }
    with pytest.raises(ValidationError):
        Timeline.model_validate(document)


def test_unknown_source_kind_is_rejected(document: Document) -> None:
    document["items"][0]["source"] = {"kind": "url", "url": "https://example.test"}
    with pytest.raises(ValidationError):
        Timeline.model_validate(document)


def test_voice_line_text_cannot_be_empty(document: Document) -> None:
    document["items"][3]["source"]["text"] = ""
    with pytest.raises(ValidationError):
        Timeline.model_validate(document)


@pytest.mark.parametrize("duration", [0, -1])
def test_duration_must_be_positive(document: Document, duration: int) -> None:
    document["items"][0]["duration_ms"] = duration
    with pytest.raises(ValidationError):
        Timeline.model_validate(document)


def test_start_cannot_be_negative(document: Document) -> None:
    document["items"][0]["start_ms"] = -1
    with pytest.raises(ValidationError):
        Timeline.model_validate(document)


def test_unknown_camera_move_is_rejected(document: Document) -> None:
    document["items"][0]["effects"]["camera"] = "shake"
    with pytest.raises(ValidationError):
        Timeline.model_validate(document)


@pytest.mark.parametrize(("field", "value"), [("duck_under_voice_db", 1), ("gain_db", 25)])
def test_audio_gain_bounds(document: Document, field: str, value: float) -> None:
    document["items"][3]["audio"][field] = value
    with pytest.raises(ValidationError):
        Timeline.model_validate(document)


def test_effects_and_audio_default_when_missing(document: Document) -> None:
    item = Timeline.model_validate(document).items[2]
    assert item.effects.camera == CameraMove.NONE
    assert item.effects.transition_in is None
    assert item.audio.gain_db == 0


def test_duration_is_latest_item_end(document: Document) -> None:
    timeline = Timeline.model_validate(document)
    assert timeline.items[1].end_ms == 7500
    assert timeline.duration_ms == 7500


def test_empty_timeline_has_zero_duration(document: Document) -> None:
    document["items"] = []
    assert Timeline.model_validate(document).duration_ms == 0


def test_json_round_trip_is_lossless(document: Document) -> None:
    timeline = Timeline.model_validate(document)
    again = Timeline.model_validate(timeline.model_dump(mode="json"))
    assert again == timeline

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
