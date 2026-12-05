# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/ai-media-core/tests/timeline/conftest.py
# Responsibility:   Implements conftest.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
import copy
from collections.abc import Callable
from typing import Any

import pytest

Document = dict[str, Any]


def _document() -> Document:
    return {
        "schema_version": 1,
        "canvas": {"width": 1920, "height": 1080, "fps": 30, "background": "#000000"},
        "tracks": [
            {"id": "video", "kind": "video"},
            {"id": "captions", "kind": "text"},
            {"id": "voice", "kind": "audio"},
        ],
        "items": [
            {
                "id": "shot-1",
                "track": "video",
                "start_ms": 0,
                "duration_ms": 4000,
                "source": {"kind": "clip", "clip_id": "clip-1"},
                "effects": {"camera": "zoom_in", "transition_in": None},
            },
            {
                "id": "shot-2",
                "track": "video",
                "start_ms": 3500,
                "duration_ms": 4000,
                "source": {"kind": "clip", "clip_id": "clip-2"},
                "effects": {"camera": "none", "transition_in": {"id": "fade", "duration_ms": 500}},
            },
            {
                "id": "caption-1",
                "track": "captions",
                "start_ms": 0,
                "duration_ms": 4000,
                "source": {"kind": "text", "text": "Zażółć gęślą jaźń"},
            },
            {
                "id": "voice-1",
                "track": "voice",
                "start_ms": 0,
                "duration_ms": 4000,
                "source": {"kind": "voice_line", "text": "Dzień dobry"},
                "audio": {
                    "gain_db": 0,
                    "duck_under_voice_db": 0,
                    "fade_in_ms": 0,
                    "fade_out_ms": 0,
                },
            },
        ],
    }


@pytest.fixture
def make_document() -> Callable[[], Document]:
    return lambda: copy.deepcopy(_document())


@pytest.fixture
def document(make_document: Callable[[], Document]) -> Document:
    return make_document()

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
