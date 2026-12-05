# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/ai-media-core/tests/timeline/test_shots.py
# Responsibility:   Implements test_shots.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
import json
from pathlib import Path
from typing import Any

import pytest
from nexus_media.timeline import (
    Aspect,
    CameraMove,
    Item,
    Shot,
    TextSource,
    Timeline,
    shots_to_timeline,
    validate_timeline,
)
from nexus_media.timeline.shots import VOICE_DUCK_DB


def two_shots() -> list[Shot]:
    return [
        Shot(clip_id="clip-1", seconds=4, caption="Pierwsze", camera=CameraMove.ZOOM_IN),
        Shot(clip_id="clip-2", seconds=3.5, narration="Drugie zdanie"),
    ]


def items_on(timeline: Timeline, track: str) -> list[Item]:
    return [item for item in timeline.items if item.track == track]


def test_result_is_a_valid_timeline() -> None:
    timeline = shots_to_timeline(
        two_shots(), transition="fade", title="Tytuł", music_library_item_id="music-1"
    )
    assert validate_timeline(timeline.model_dump(mode="json")) == []


def test_shots_follow_one_another_on_video_track() -> None:
    video = items_on(shots_to_timeline(two_shots()), "video")
    assert [(item.id, item.start_ms, item.duration_ms) for item in video] == [
        ("shot-1", 0, 4000),
        ("shot-2", 4000, 3500),
    ]


def test_shot_maps_file_and_camera() -> None:
    first = items_on(shots_to_timeline(two_shots()), "video")[0]
    assert first.source.kind == "clip"
    assert first.source.clip_id == "clip-1"
    assert first.effects.camera == CameraMove.ZOOM_IN


@pytest.mark.parametrize("move", list(CameraMove))
def test_every_camera_move_is_kept(move: CameraMove) -> None:
    timeline = shots_to_timeline([Shot(clip_id="clip-1", seconds=2, camera=move)])
    assert timeline.items[0].effects.camera == move


def test_transition_overlaps_next_shot() -> None:
    timeline = shots_to_timeline(two_shots(), transition="fade", transition_ms=500)
    first, second = items_on(timeline, "video")
    assert second.start_ms == first.end_ms - 500
    assert second.effects.transition_in is not None
    assert second.effects.transition_in.id == "fade"
    assert second.effects.transition_in.duration_ms == 500
    assert timeline.duration_ms == 7000


def test_first_shot_never_has_transition() -> None:
    first = items_on(shots_to_timeline(two_shots(), transition="fade"), "video")[0]
    assert first.effects.transition_in is None


def test_transition_is_limited_to_half_of_shorter_shot() -> None:
    shots = [Shot(clip_id="a", seconds=4), Shot(clip_id="b", seconds=0.6)]
    second = items_on(shots_to_timeline(shots, transition="fade", transition_ms=2000), "video")[1]
    assert second.effects.transition_in is not None
    assert second.effects.transition_in.duration_ms == 300


def test_without_transition_name_shots_do_not_overlap() -> None:
    video = items_on(shots_to_timeline(two_shots(), transition_ms=500), "video")
    assert video[1].start_ms == video[0].end_ms
    assert video[1].effects.transition_in is None


def test_caption_goes_to_text_track_with_shot_timing() -> None:
    timeline = shots_to_timeline(two_shots())
    captions = items_on(timeline, "captions")
    assert [(item.id, item.start_ms, item.duration_ms) for item in captions] == [
        ("caption-1", 0, 4000)
    ]
    assert captions[0].source.kind == "text"
    assert captions[0].source.text == "Pierwsze"


def test_blank_caption_and_narration_create_no_items() -> None:
    timeline = shots_to_timeline([Shot(clip_id="a", seconds=2, caption="  ", narration="\n")])
    assert {track.id for track in timeline.tracks} == {"video"}


def test_text_is_trimmed() -> None:
    timeline = shots_to_timeline([Shot(clip_id="a", seconds=2, caption="  Napis  ")])
    source = items_on(timeline, "captions")[0].source
    assert isinstance(source, TextSource)
    assert source.text == "Napis"


def test_narration_starts_with_its_shot() -> None:
    timeline = shots_to_timeline(two_shots(), transition="fade")
    voice = items_on(timeline, "voice")
    assert [(item.id, item.start_ms) for item in voice] == [("voice-2", 3500)]
    assert voice[0].source.kind == "voice_line"
    assert voice[0].source.text == "Drugie zdanie"


def test_title_is_shown_at_start_and_capped() -> None:
    short = shots_to_timeline([Shot(clip_id="a", seconds=2)], title="Tytuł")
    long = shots_to_timeline([Shot(clip_id="a", seconds=10)], title="Tytuł")
    assert items_on(short, "title")[0].duration_ms == 2000
    assert items_on(long, "title")[0].duration_ms == 3000


def test_music_spans_whole_film_and_ducks_under_narration() -> None:
    timeline = shots_to_timeline(two_shots(), music_library_item_id="music-1")
    music = items_on(timeline, "music")[0]
    assert (music.start_ms, music.duration_ms) == (0, 7500)
    assert music.audio.duck_under_voice_db == VOICE_DUCK_DB
    assert music.audio.fade_out_ms == 1000


def test_voice_duck_is_about_35_percent() -> None:
    assert VOICE_DUCK_DB == -9.1


def test_music_does_not_duck_without_narration() -> None:
    shots = [Shot(clip_id="a", seconds=2)]
    music = items_on(shots_to_timeline(shots, music_library_item_id="m"), "music")[0]
    assert music.audio.duck_under_voice_db == 0
    assert music.audio.fade_out_ms == 1000


def test_no_music_track_without_selection() -> None:
    assert "music" not in {track.id for track in shots_to_timeline(two_shots()).tracks}


@pytest.mark.parametrize(
    ("aspect", "size"),
    [("16:9", (1920, 1080)), ("9:16", (1080, 1920)), ("1:1", (1080, 1080)), ("4:5", (1080, 1350))],
)
def test_aspect_sets_canvas(aspect: Aspect, size: tuple[int, int]) -> None:
    timeline = shots_to_timeline(two_shots(), aspect=aspect)
    assert (timeline.canvas.width, timeline.canvas.height) == size
    assert timeline.canvas.fps == 30


def test_empty_shot_list_is_rejected() -> None:
    with pytest.raises(ValueError, match="co najmniej jedno ujęcie"):
        shots_to_timeline([])


def test_non_positive_duration_is_rejected() -> None:
    with pytest.raises(ValueError, match="Ujęcie 2"):
        shots_to_timeline([Shot(clip_id="a", seconds=1), Shot(clip_id="b", seconds=0)])


def test_tracks_are_listed_in_stacking_order() -> None:
    timeline = shots_to_timeline(
        two_shots(), title="T", music_library_item_id="m", transition="fade"
    )
    assert [track.id for track in timeline.tracks] == [
        "video",
        "title",
        "captions",
        "voice",
        "music",
    ]


MAPPING_CASES = json.loads(
    (
        Path(__file__).parents[4] / "contracts" / "schemas" / "ai" / "media-timeline" / "shot-mapping-cases.json"
    ).read_text(encoding="utf-8")
)


@pytest.mark.parametrize("case", MAPPING_CASES, ids=[case["name"] for case in MAPPING_CASES])
def test_mapping_matches_shared_cases(case: dict[str, Any]) -> None:
    shots = [
        Shot(
            clip_id=entry["clip_id"],
            seconds=entry["seconds"],
            caption=entry.get("caption", ""),
            camera=CameraMove(entry.get("camera", "none")),
            narration=entry.get("narration", ""),
        )
        for entry in case["shots"]
    ]
    timeline = shots_to_timeline(shots, **case["options"])
    assert timeline.model_dump(mode="json") == case["expected"]
    assert validate_timeline(case["expected"]) == []

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
