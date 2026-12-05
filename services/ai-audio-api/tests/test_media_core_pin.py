# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/ai-audio-api/tests/test_media_core_pin.py
# Responsibility:   Implements test_media_core_pin.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
import re
from importlib.metadata import version
from pathlib import Path

SERVICE_ROOT = Path(__file__).resolve().parents[1]
MEDIA_CORE_ROOT = SERVICE_ROOT.parents[1] / "packages" / "ai-media-core"
VERSION_LINE = re.compile(r'^version = "([^"]+)"$', re.MULTILINE)
PIN_LINE = re.compile(r'^\s*"nexus-media-core==([^"]+)",?$', re.MULTILINE)


def _media_core_version() -> str:
    match = VERSION_LINE.search((MEDIA_CORE_ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    assert match
    return match.group(1)


def test_service_pins_exact_media_core_version() -> None:
    match = PIN_LINE.search((SERVICE_ROOT / "pyproject.toml").read_text(encoding="utf-8"))

    assert match
    assert match.group(1) == _media_core_version()


def test_installed_media_core_matches_pin() -> None:
    assert version("nexus-media-core") == _media_core_version()

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
