# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/ai-media-core/tests/timeline/test_validation.py
# Responsibility:   Implements test_validation.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
from typing import Any

import pytest
from nexus_media.timeline import (
    Timeline,
    TimelineInvalid,
    TrackKind,
    parse_timeline,
    validate_timeline,
)

Document = dict[str, Any]


def codes(document: object, **options: Any) -> list[str]:
    return [issue.code for issue in validate_timeline(document, **options)]


def test_valid_document_has_no_issues(document: Document) -> None:
    assert validate_timeline(document) == []


def test_document_must_be_an_object() -> None:
    assert codes([]) == ["schema.type"]


@pytest.mark.parametrize("version", [0, 2, "1", None])
def test_unsupported_schema_version(document: Document, version: object) -> None:
    document["schema_version"] = version
    assert codes(document) == ["unsupported_schema_version"]


def test_missing_schema_version_is_unsupported(document: Document) -> None:
    del document["schema_version"]
    assert codes(document) == ["unsupported_schema_version"]


def test_schema_issue_points_at_field(document: Document) -> None:
    document["items"][1]["duration_ms"] = 0
    issues = validate_timeline(document)
    assert [issue.path for issue in issues] == ["$.items[1].duration_ms"]
    assert issues[0].code.startswith("schema.")


def test_all_schema_issues_are_reported(document: Document) -> None:
    document["canvas"]["fps"] = 0
    document["items"][0]["start_ms"] = -5
    assert len(validate_timeline(document)) == 2


def test_duplicate_track_id(document: Document) -> None:
    document["tracks"].append({"id": "video", "kind": "overlay"})
    assert codes(document) == ["duplicate_track_id"]


def test_duplicate_item_id(document: Document) -> None:
    document["items"][3]["id"] = "caption-1"
    assert codes(document) == ["duplicate_item_id"]


def test_unknown_track(document: Document) -> None:
    document["items"][2]["track"] = "subtitles"
    assert codes(document) == ["unknown_track"]


@pytest.mark.parametrize(
    ("index", "source"),
    [
        (0, {"kind": "text", "text": "Napis"}),
        (2, {"kind": "clip", "clip_id": "clip-1"}),
        (3, {"kind": "template", "template_id": "campaign", "params": {}}),
    ],
)
def test_source_must_fit_track_kind(document: Document, index: int, source: Document) -> None:
    document["items"][index]["source"] = source
    assert codes(document) == ["source_not_allowed_on_track"]


def test_audio_track_accepts_library_item(document: Document) -> None:
    document["items"][3]["source"] = {"kind": "library_item", "library_item_id": "music-1"}
    assert validate_timeline(document) == []


def test_camera_only_on_video_and_overlay(document: Document) -> None:
    document["items"][2]["effects"] = {"camera": "pan_left", "transition_in": None}
    assert codes(document) == ["camera_not_allowed"]


def test_overlay_track_accepts_camera(document: Document) -> None:
    document["tracks"].append({"id": "logo", "kind": "overlay"})
    document["items"].append(
        {
            "id": "logo-1",
            "track": "logo",
            "start_ms": 0,
            "duration_ms": 1000,
            "source": {"kind": "clip", "clip_id": "clip-3"},
            "effects": {"camera": "zoom_out", "transition_in": None},
        }
    )
    assert validate_timeline(document) == []


def test_transition_only_on_video_track(document: Document) -> None:
    document["items"][2]["effects"] = {
        "camera": "none",
        "transition_in": {"id": "fade", "duration_ms": 100},
    }
    assert codes(document) == ["transition_not_allowed"]


def test_audio_settings_only_on_audio_track(document: Document) -> None:
    document["items"][0]["audio"] = {"gain_db": -3}
    assert codes(document) == ["audio_settings_not_allowed"]


def test_fades_cannot_exceed_item_duration(document: Document) -> None:
    document["items"][3]["audio"] = {"fade_in_ms": 3000, "fade_out_ms": 1500}
    assert codes(document) == ["fade_exceeds_duration"]


def test_project_kind_restricts_track_kinds(document: Document) -> None:
    assert "track_kind_not_allowed" in codes(document, allowed_track_kinds={TrackKind.AUDIO})


def test_audio_project_accepts_audio_only_document(document: Document) -> None:
    document["tracks"] = [document["tracks"][2]]
    document["items"] = [document["items"][3]]
    assert validate_timeline(document, allowed_track_kinds={TrackKind.AUDIO}) == []


def test_first_item_cannot_have_transition(document: Document) -> None:
    document["items"][0]["effects"]["transition_in"] = {"id": "fade", "duration_ms": 100}
    assert "transition_without_previous" in codes(document)


def test_video_items_cannot_overlap_without_transition(document: Document) -> None:
    document["items"][1]["effects"]["transition_in"] = None
    assert codes(document) == ["overlap"]


def test_gap_is_not_a_transition(document: Document) -> None:
    document["items"][1]["start_ms"] = 4000
    assert codes(document) == ["overlap"]


def test_gap_between_items_without_transition_is_allowed(document: Document) -> None:
    document["items"][1]["start_ms"] = 5000
    document["items"][1]["effects"]["transition_in"] = None
    assert validate_timeline(document) == []


def test_transition_longer_than_half_of_shorter_item(document: Document) -> None:
    document["items"][1]["start_ms"] = 1000
    document["items"][1]["effects"]["transition_in"]["duration_ms"] = 3000
    assert codes(document) == ["transition_too_long"]


def test_overlap_with_non_adjacent_item(document: Document) -> None:
    document["items"][0]["duration_ms"] = 9000
    document["items"][1]["start_ms"] = 8500
    document["items"].append(
        {
            "id": "shot-3",
            "track": "video",
            "start_ms": 8000,
            "duration_ms": 1000,
            "source": {"kind": "clip", "clip_id": "clip-3"},
        }
    )
    assert "overlap" in codes(document)


def test_item_order_in_document_does_not_matter(document: Document) -> None:
    document["items"][0], document["items"][1] = document["items"][1], document["items"][0]
    assert validate_timeline(document) == []


def test_text_and_audio_items_may_overlap(document: Document) -> None:
    document["items"].append(
        {
            "id": "caption-2",
            "track": "captions",
            "start_ms": 1000,
            "duration_ms": 4000,
            "source": {"kind": "text", "text": "Drugi napis"},
        }
    )
    document["items"].append(
        {
            "id": "voice-2",
            "track": "voice",
            "start_ms": 1000,
            "duration_ms": 2000,
            "source": {"kind": "voice_line", "text": "Drugie zdanie"},
        }
    )
    assert validate_timeline(document) == []


def test_issues_from_several_rules_are_collected(document: Document) -> None:
    document["items"][2]["track"] = "subtitles"
    document["items"][3]["id"] = "shot-1"
    assert sorted(codes(document)) == ["duplicate_item_id", "unknown_track"]


def test_parse_returns_timeline(document: Document) -> None:
    assert isinstance(parse_timeline(document), Timeline)


def test_parse_raises_with_all_issues(document: Document) -> None:
    document["items"][2]["track"] = "subtitles"
    document["items"][3]["id"] = "shot-1"
    with pytest.raises(TimelineInvalid) as raised:
        parse_timeline(document)
    assert len(raised.value.issues) == 2
    assert "unknown_track" not in str(raised.value)
    assert "subtitles" in str(raised.value)

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
