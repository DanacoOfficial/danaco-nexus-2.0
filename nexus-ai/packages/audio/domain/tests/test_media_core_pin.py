import re
from importlib.metadata import version
from pathlib import Path

DOMAIN_ROOT = Path(__file__).resolve().parents[1]
MEDIA_CORE_ROOT = DOMAIN_ROOT.parents[1] / "media-core"
VERSION_LINE = re.compile(r'^version = "([^"]+)"$', re.MULTILINE)
PIN_LINE = re.compile(r'^dependencies = \["nexus-media-core==([^"]+)"\]$', re.MULTILINE)


def _media_core_version() -> str:
    match = VERSION_LINE.search((MEDIA_CORE_ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    assert match
    return match.group(1)


def test_domain_pins_exact_media_core_version() -> None:
    match = PIN_LINE.search((DOMAIN_ROOT / "pyproject.toml").read_text(encoding="utf-8"))

    assert match
    assert match.group(1) == _media_core_version()


def test_installed_media_core_matches_pin() -> None:
    assert version("nexus-media-core") == _media_core_version()
