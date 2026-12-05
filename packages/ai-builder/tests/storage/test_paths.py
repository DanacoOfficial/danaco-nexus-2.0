# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/ai-builder/tests/storage/test_paths.py
# Responsibility:   Implements test_paths.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
import pytest
from nexus_builder_domain.storage.errors import SiteError
from nexus_builder_domain.storage.limits import SiteLimits
from nexus_builder_domain.storage.paths import (
    check_address,
    check_file_path,
    check_path,
    is_text_path,
    media_type,
)


@pytest.mark.parametrize(
    "path",
    [
        "../etc/passwd",
        "a/../../b.html",
        "/etc/passwd",
        "C:/x.html",
        "a\\b.html",
        ".env",
        "css/.ukryty.css",
        "a\x00.html",
        "a/../b.html",
        "spacja w nazwie.html",
        "a" * 101 + ".html",
    ],
)
def test_path_rejects_escapes_and_unsafe_names(path: str) -> None:
    with pytest.raises(SiteError, match="Nieprawidłowa ścieżka"):
        check_path(path)


def test_path_is_normalized() -> None:
    assert check_path("./css//style.css") == "css/style.css"
    assert check_path("  a/b.html ") == "a/b.html"


def test_empty_path_depends_on_flag() -> None:
    assert check_path("", allow_empty=True) == ""
    assert check_path("./", allow_empty=True) == ""
    for empty in ("", "  ", "./", "."):
        with pytest.raises(SiteError, match="Podaj ścieżkę"):
            check_path(empty)


def test_path_depth_follows_limits() -> None:
    assert check_path("a/b/c/d/e/f/g/h.html") == "a/b/c/d/e/f/g/h.html"
    with pytest.raises(SiteError, match="zbyt głęboka"):
        check_path("a/b/c/d/e/f/g/h/i.html")
    assert check_path("a/b/c.html", SiteLimits(max_depth=3)) == "a/b/c.html"
    with pytest.raises(SiteError, match="najwyżej 2 poziomów"):
        check_path("a/b/c.html", SiteLimits(max_depth=2))


def test_address_is_normalized() -> None:
    assert check_address(" Kawiarnia-2026 ") == "kawiarnia-2026"
    assert check_address("a") == "a"
    assert check_address("a" * 48) == "a" * 48


@pytest.mark.parametrize(
    "bad", ["-zle", "zle-", "a" * 49, "ze spacją", ".meta", "..", "strona_1", "", "ż"]
)
def test_address_rejects_invalid(bad: str) -> None:
    with pytest.raises(SiteError, match="Nieprawidłowy adres"):
        check_address(bad)


def test_file_path_requires_allowed_suffix() -> None:
    assert check_file_path("img/Logo.PNG") == "img/Logo.PNG"
    with pytest.raises(SiteError, match="Niedozwolony typ pliku .php"):
        check_file_path("skrypt.php")
    with pytest.raises(SiteError, match=r"\(brak rozszerzenia\)"):
        check_file_path("README")


def test_text_and_media_type_follow_suffix() -> None:
    assert is_text_path("css/a.CSS")
    assert not is_text_path("img/a.png")
    assert media_type("index.html") == "text/html"
    assert media_type("a.mjs") == "text/javascript"
    assert media_type("fonty/a.woff2") == "font/woff2"
    assert media_type("manifest.webmanifest") == "application/manifest+json"
    assert media_type("noext") == "application/octet-stream"

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
