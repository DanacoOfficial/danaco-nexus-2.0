# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/ai-media-core/tests/ffmpeg/test_golden_montage.py
# Responsibility:   Implements test_golden_montage.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
import re
from pathlib import Path
from typing import Any

import pytest
from nexus_media.ffmpeg import (
    LoudnessTarget,
    MediaFile,
    MontageError,
    MontageOptions,
    build_montage,
    get_preset,
    render_montage,
)
from nexus_media.local_runner import LocalRunner
from nexus_media.timeline import CameraMove, Shot, shots_to_timeline

from .conftest import probe, requires_ffmpeg, run_tool

pytestmark = requires_ffmpeg

TRANSITION_S = 0.5
SHOT_S = 3.0
CAPTION = "Zażółć gęślą jaźń: \"cudzysłów\" i 'apostrof' [100%]"


def _shots() -> list[Shot]:
    cameras = [CameraMove.ZOOM_IN, CameraMove.PAN_LEFT, CameraMove.NONE]
    return [
        Shot("photo-1", SHOT_S, CAPTION, cameras[0], "Pierwsze ujęcie."),
        Shot("photo-2", SHOT_S, "Drugi napis", cameras[1]),
        Shot("clip-1", SHOT_S, "Klip krótszy od ujęcia", cameras[2]),
        Shot("photo-3", SHOT_S, "Czwarty", CameraMove.ZOOM_OUT),
        Shot("clip-2", SHOT_S, "Piąty", CameraMove.NONE),
        Shot("photo-4", SHOT_S, "Szósty", CameraMove.PAN_RIGHT),
    ]


def _render(
    tmp_path: Path, assets: dict[str, MediaFile], options: MontageOptions, **kwargs: Any
) -> Path:
    timeline = shots_to_timeline(_shots(), music_library_item_id="music", **kwargs)
    plan = build_montage(timeline, assets, options)
    output = tmp_path / "wynik.mp4"
    render_montage(plan, get_preset("social-9x16"), str(output), LocalRunner(tmp_path))
    return output


def _number(pattern: str, text: str) -> float:
    found = re.search(pattern, text)
    assert found is not None, pattern
    return float(found.group(1))


def _measure(path: Path) -> tuple[float, float]:
    report = run_tool(
        ["ffmpeg", "-nostats", "-hide_banner", "-i", str(path), "-af",
         "ebur128=peak=true", "-f", "null", "-"]
    )  # fmt: skip
    summary = report.rsplit("Summary:", 1)[1]
    integrated = _number(r"I:\s+(-?[\d.]+) LUFS", summary)
    true_peak = _number(r"True peak:\s+Peak:\s+(-?[\d.]+) dBFS", summary)
    return integrated, true_peak


@pytest.mark.parametrize("transition", ["fade", "romb"])
def test_six_shots_render_with_expected_duration_size_and_loudness(
    tmp_path: Path,
    assets: dict[str, MediaFile],
    options: MontageOptions,
    transition: str,
) -> None:
    if transition not in options.transitions.names():
        pytest.skip("Brak katalogu przejść xfade-danaco na tym serwerze.")
    output = _render(tmp_path, assets, options, aspect="9:16", transition=transition)
    info = probe(output)
    video = next(s for s in info["streams"] if s["codec_type"] == "video")
    audio = next(s for s in info["streams"] if s["codec_type"] == "audio")
    expected = 6 * SHOT_S - 5 * TRANSITION_S
    frame = 1 / 30
    assert float(info["format"]["duration"]) == pytest.approx(expected, abs=frame)
    assert (video["width"], video["height"]) == (1080, 1920)
    assert video["r_frame_rate"] == "30/1"
    assert audio["sample_rate"] == "48000"
    integrated, true_peak = _measure(output)
    assert integrated == pytest.approx(-16.0, abs=0.5)
    assert true_peak <= -1.5


def test_hard_cuts_sum_durations(
    tmp_path: Path, assets: dict[str, MediaFile], options: MontageOptions
) -> None:
    output = _render(tmp_path, assets, options, aspect="16:9")
    info = probe(output)
    video = next(s for s in info["streams"] if s["codec_type"] == "video")
    assert (video["width"], video["height"]) == (1920, 1080)
    assert float(info["format"]["duration"]) == pytest.approx(6 * SHOT_S, abs=1 / 30)


def test_caption_with_diacritics_and_quotes_is_stored_verbatim(
    assets: dict[str, MediaFile], options: MontageOptions
) -> None:
    timeline = shots_to_timeline(_shots(), aspect="9:16")
    plan = build_montage(timeline, assets, options)
    assert plan.text_files["text-caption-1.txt"].replace("\n", " ") == CAPTION
    assert "Zażółć" not in plan.script()


def test_video_only_montage_has_no_audio_pass(
    tmp_path: Path, assets: dict[str, MediaFile], options: MontageOptions
) -> None:
    plan = build_montage(shots_to_timeline(_shots()[1:3]), assets, options)
    assert plan.audio_label is None
    output = tmp_path / "bez-dzwieku.mp4"
    render_montage(plan, get_preset("web-h264"), str(output), LocalRunner(tmp_path))
    streams = [s["codec_type"] for s in probe(output)["streams"]]
    assert streams == ["video"]


def test_missing_media_is_reported(options: MontageOptions) -> None:
    with pytest.raises(MontageError, match="Brak pliku wejściowego"):
        build_montage(shots_to_timeline(_shots()[:1]), {}, options)


def test_ducking_requires_voice(assets: dict[str, MediaFile], options: MontageOptions) -> None:
    shots = [Shot("photo-1", SHOT_S)]
    timeline = shots_to_timeline(shots, music_library_item_id="music")
    music = next(item for item in timeline.items if item.id == "music")
    ducked = music.model_copy(
        update={"audio": music.audio.model_copy(update={"duck_under_voice_db": -9})}
    )
    timeline = timeline.model_copy(
        update={"items": [ducked if item.id == "music" else item for item in timeline.items]}
    )
    with pytest.raises(MontageError, match="lektorem"):
        build_montage(timeline, assets, options)


def test_target_can_be_changed(
    tmp_path: Path, assets: dict[str, MediaFile], options: MontageOptions
) -> None:
    timeline = shots_to_timeline(_shots()[:2], music_library_item_id="music")
    plan = build_montage(timeline, assets, options)
    output = tmp_path / "cichy.mp4"
    render_montage(
        plan, get_preset("web-h264"), str(output), LocalRunner(tmp_path), LoudnessTarget(-23.0)
    )
    integrated, _ = _measure(output)
    assert integrated == pytest.approx(-23.0, abs=0.7)

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
