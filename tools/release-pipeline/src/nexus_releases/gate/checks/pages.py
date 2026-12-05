# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           tools/release-pipeline/src/nexus_releases/gate/checks/pages.py
# Responsibility:   Implements pages.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Ścieżki stron z `[accessibility]` i serwer podglądu uruchamiany na czas kontroli „Dostępność”, „Lighthouse” i „Język tekstów publicznych”."""

from __future__ import annotations

import contextlib
import shlex
import time
import urllib.error
import urllib.request
from collections.abc import Iterator
from dataclasses import dataclass

from ...errors import ReleaseError
from ..context import Context
from ..run import in_background

SERVER_STARTUP_TIMEOUT_S = 90
PROBE_INTERVAL_S = 0.5


@dataclass(frozen=True)
class Pages:
    url: str
    paths: tuple[str, ...]
    public: tuple[str, ...]
    server: str | None

    def urls(self) -> list[str]:
        return [self.url.rstrip("/") + path for path in self.paths]


def load_pages(context: Context) -> Pages | None:
    """`None`, gdy repozytorium nie zadeklarowało ścieżek (kontrola nie ma czego sprawdzać)."""
    settings = context.release.get("accessibility", {})
    paths = tuple(settings.get("paths", []))
    if not paths:
        return None
    if "base_url" not in settings:
        raise ReleaseError("nexus-release.toml: [accessibility] ma `paths`, ale brak `base_url`.")
    return Pages(
        settings["base_url"],
        paths,
        tuple(settings.get("public_paths", [])),
        settings.get("serve"),
    )


def _responds(url: str) -> bool:
    try:
        with urllib.request.urlopen(url, timeout=5):  # noqa: S310
            return True
    except urllib.error.HTTPError:
        return True
    except OSError:
        return False


@contextlib.contextmanager
def preview_server(context: Context, pages: Pages) -> Iterator[None]:
    """Uruchamia `[accessibility] serve` (jeśli podano) i czeka, aż `base_url` odpowie."""
    if pages.server is None:
        yield
        return
    if _responds(pages.url):
        raise ReleaseError(
            f"{pages.url} odpowiada przed startem serwera podglądu `{pages.server}`: "
            "port zajmuje inny proces (np. podgląd z wcześniejszej kontroli jakości); zatrzymaj go."
        )
    with in_background(shlex.split(pages.server), context.directory) as process:
        deadline = time.monotonic() + SERVER_STARTUP_TIMEOUT_S
        while not _responds(pages.url):
            if process.poll() is not None or time.monotonic() > deadline:
                raise ReleaseError(f"serwer podglądu `{pages.server}` nie odpowiada na {pages.url}.")
            time.sleep(PROBE_INTERVAL_S)
        yield

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
