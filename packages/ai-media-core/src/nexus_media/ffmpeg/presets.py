# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/ai-media-core/src/nexus_media/ffmpeg/presets.py
# Responsibility:   Implements presets.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Presety kodowania wyniku montażu."""

from dataclasses import dataclass

AUDIO_SAMPLE_RATE = 48000
KEYFRAME_INTERVAL_S = 2


@dataclass(frozen=True)
class EncodingPreset:
    name: str
    extension: str
    video_codec: str
    video_options: tuple[str, ...]
    pixel_format: str
    audio_codec: str
    audio_options: tuple[str, ...]
    container_options: tuple[str, ...] = ()

    def arguments(self, fps: int, has_audio: bool) -> list[str]:
        args = ["-c:v", self.video_codec, *self.video_options, "-pix_fmt", self.pixel_format]
        if self.video_codec in {"libx264", "libsvtav1"}:
            args += ["-g", str(fps * KEYFRAME_INTERVAL_S)]
        if has_audio:
            args += ["-c:a", self.audio_codec, *self.audio_options, "-ar", str(AUDIO_SAMPLE_RATE)]
        return [*args, *self.container_options]


PRESETS: dict[str, EncodingPreset] = {
    preset.name: preset
    for preset in (
        EncodingPreset(
            name="web-h264",
            extension="mp4",
            video_codec="libx264",
            video_options=("-preset", "medium", "-crf", "23", "-profile:v", "high"),
            pixel_format="yuv420p",
            audio_codec="aac",
            audio_options=("-b:a", "192k"),
            container_options=("-movflags", "+faststart"),
        ),
        EncodingPreset(
            name="web-av1",
            extension="mp4",
            video_codec="libsvtav1",
            video_options=("-preset", "6", "-crf", "30", "-svtav1-params", "lp=6"),
            pixel_format="yuv420p10le",
            audio_codec="aac",
            audio_options=("-b:a", "192k"),
            container_options=("-movflags", "+faststart"),
        ),
        EncodingPreset(
            name="social-9x16",
            extension="mp4",
            video_codec="libx264",
            video_options=("-preset", "medium", "-crf", "21", "-profile:v", "high"),
            pixel_format="yuv420p",
            audio_codec="aac",
            audio_options=("-b:a", "160k"),
            container_options=("-movflags", "+faststart"),
        ),
        EncodingPreset(
            name="master-prores",
            extension="mov",
            video_codec="prores_ks",
            video_options=("-profile:v", "3"),
            pixel_format="yuv422p10le",
            audio_codec="pcm_s24le",
            audio_options=(),
        ),
    )
}


def get_preset(name: str) -> EncodingPreset:
    try:
        return PRESETS[name]
    except KeyError:
        raise ValueError(f"Nieznany preset kodowania: {name}.") from None

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
