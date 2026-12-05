# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/ai-media-core/tests/ffmpeg/test_escaping_and_presets.py
# Responsibility:   Implements test_escaping_and_presets.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
import pytest
from nexus_media.ffmpeg.escaping import format_seconds, quote_option_value
from nexus_media.ffmpeg.presets import PRESETS, get_preset


def test_quote_option_value_escapes_both_layers() -> None:
    assert quote_option_value("a:b") == "'a\\:b'"
    assert quote_option_value("it's") == "'it\\'\\''s'"


def test_format_seconds_uses_three_decimals() -> None:
    assert format_seconds(1500) == "1.500"
    assert format_seconds(7) == "0.007"


def test_every_preset_has_matching_extension_and_audio() -> None:
    for name, preset in PRESETS.items():
        assert preset.name == name
        arguments = preset.arguments(30, True)
        assert "-c:a" in arguments and "48000" in arguments
        assert "-c:a" not in preset.arguments(30, False)


def test_h264_presets_set_keyframe_interval_from_fps() -> None:
    arguments = get_preset("web-h264").arguments(30, False)
    assert arguments[arguments.index("-g") + 1] == "60"


def test_unknown_preset_is_rejected() -> None:
    with pytest.raises(ValueError, match="Nieznany preset"):
        get_preset("nie-ma")

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
