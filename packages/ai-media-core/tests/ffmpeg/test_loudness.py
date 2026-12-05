# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/ai-media-core/tests/ffmpeg/test_loudness.py
# Responsibility:   Implements test_loudness.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
import pytest
from nexus_media.ffmpeg.loudness import (
    LoudnessError,
    LoudnessTarget,
    measure_filter,
    parse_measurement,
)

MEASUREMENT = """
[Parsed_loudnorm_0 @ 0x1] 
{
	"input_i" : "-23.50",
	"input_tp" : "-4.10",
	"input_lra" : "3.20",
	"input_thresh" : "-33.80",
	"output_i" : "-16.10",
	"target_offset" : "0.30"
}
"""


def test_measurement_is_read_from_last_json_block() -> None:
    measurement = parse_measurement(MEASUREMENT)
    assert measurement.input_i == -23.5
    assert measurement.target_offset == 0.3


def test_measurement_errors() -> None:
    with pytest.raises(LoudnessError):
        parse_measurement("brak")
    with pytest.raises(LoudnessError):
        parse_measurement(MEASUREMENT.replace("-23.50", "-inf"))
    with pytest.raises(LoudnessError):
        parse_measurement('{"input_i": "x"}')


def test_measure_filter_targets_default_levels() -> None:
    assert measure_filter(LoudnessTarget()) == "loudnorm=I=-16.0:TP=-1.5:LRA=11.0:print_format=json"

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
