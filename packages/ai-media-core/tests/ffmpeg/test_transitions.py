# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/ai-media-core/tests/ffmpeg/test_transitions.py
# Responsibility:   Implements test_transitions.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
import pytest
from nexus_media.ffmpeg.transitions import (
    BUILTIN_TRANSITIONS,
    TransitionCatalog,
    UnknownTransition,
    parse_custom_transitions,
)

TSV = "nazwa\twyrazenie\topis\nromb\tif(gt(X/W,P),A,B)\tRomb.\n"


def test_builtin_catalog_has_all_xfade_transitions() -> None:
    assert len(BUILTIN_TRANSITIONS) == len(set(BUILTIN_TRANSITIONS)) == 58


def test_builtin_transition_filter() -> None:
    filter_text = TransitionCatalog({}).xfade_filter("fade", 500, 3500)
    assert filter_text == "xfade=transition=fade:duration=0.500:offset=3.500"


def test_custom_transition_uses_quoted_expression() -> None:
    catalog = TransitionCatalog(parse_custom_transitions(TSV))
    filter_text = catalog.xfade_filter("romb", 500, 1000)
    assert filter_text.startswith("xfade=transition=custom:duration=0.500:offset=1.000:expr='")
    assert "romb" in catalog.names()


def test_unknown_transition_is_rejected() -> None:
    with pytest.raises(UnknownTransition):
        TransitionCatalog({}).xfade_filter("nie-ma", 500, 0)


@pytest.mark.parametrize(
    "text",
    [
        "",
        "zly\tnaglowek\n",
        "nazwa\twyrazenie\topis\nfade\tx\topis\n",
        "nazwa\twyrazenie\topis\na\tb\n",
    ],
)
def test_invalid_catalog_is_rejected(text: str) -> None:
    with pytest.raises(ValueError):
        parse_custom_transitions(text)

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
