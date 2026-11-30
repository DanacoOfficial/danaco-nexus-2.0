# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
import configparser
from pathlib import Path

UNIT = Path(__file__).parents[3] / "deploy" / "audio" / "danaco-nexus-2-audio.service"
MEASURED_PEAK_BYTES = 2_020_147_200


def _service_section() -> dict[str, str]:
    parser = configparser.ConfigParser(strict=False, interpolation=None)
    parser.optionxform = str  # type: ignore[assignment,method-assign]
    parser.read(UNIT, encoding="utf-8")
    return dict(parser["Service"])


def _bytes(value: str) -> int:
    units = {"M": 1024**2, "G": 1024**3}
    return int(value[:-1]) * units[value[-1]]


def test_memory_limits_cover_measured_peak() -> None:
    service = _service_section()
    assert _bytes(service["MemoryHigh"]) > MEASURED_PEAK_BYTES
    assert _bytes(service["MemoryMax"]) > _bytes(service["MemoryHigh"])


def test_unit_requires_project_mounts_and_serves_audio_port() -> None:
    text = UNIT.read_text(encoding="utf-8")
    assert "RequiresMountsFor=/danaco-nexus/danaco-projects/danaco-nexus-2.0" in text
    assert "NEXUS_AUDIO_HTTP_PORT=9440" in text
    assert "/danaco/nexus" not in text
    assert "OnFailure=danaco-powiadom@%n.service" in text
