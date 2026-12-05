# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/ai-media-core/tests/frames/conftest.py
# Responsibility:   Implements conftest.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
import os
import shutil
import subprocess
from collections.abc import Callable
from pathlib import Path

import pytest

PAGE_TEMPLATE = """<!doctype html>
<html lang="pl"><head><meta charset="utf-8"><title>Strona testowa</title>
<style>html,body{margin:0;background:#101820}canvas{display:block}</style></head>
<body><canvas id="scena" width="__W__" height="__H__"></canvas>
<script>
const W = __W__, H = __H__;
const canvas = document.getElementById("scena");
const ctx = canvas.getContext("2d");
window.__plan = { title: "Strona testowa", scenes: [{ name: "ruch", ms: __MS__ }] };
window.__scena = { czas: __MS__ };
window.__seek = (ms) => {
  const t = ms / 1000;
  const g = ctx.createLinearGradient(0, 0, W, H);
  g.addColorStop(0, `hsl(${(t * 12) % 360}, 60%, 25%)`);
  g.addColorStop(1, `hsl(${(t * 12 + 120) % 360}, 60%, 15%)`);
  ctx.fillStyle = g;
  ctx.fillRect(0, 0, W, H);
  for (let i = 0; i < 40; i++) {
    const x = ((i * 97 + t * (30 + i * 3)) % (W + 200)) - 100;
    const y = H / 2 + Math.sin(t * 1.3 + i) * (H / 3);
    ctx.fillStyle = `hsla(${i * 9}, 80%, 60%, 0.7)`;
    ctx.beginPath();
    ctx.arc(x, y, 30 + (i % 5) * 8, 0, Math.PI * 2);
    ctx.fill();
  }
  ctx.fillStyle = "#fff";
  ctx.font = "64px sans-serif";
  ctx.fillText(`Zażółć gęślą jaźń ${t.toFixed(2)} s`, 80, 120);
};
window.__seek(0);
window.__gotowe = true;
</script></body></html>
"""


def write_page(directory: Path, width: int, height: int, duration_ms: int) -> str:
    page = directory / "strona.html"
    page.write_text(
        PAGE_TEMPLATE.replace("__W__", str(width))
        .replace("__H__", str(height))
        .replace("__MS__", str(duration_ms)),
        encoding="utf-8",
    )
    return page.as_uri()


def _chrome_available() -> bool:
    chrome = os.environ.get("DANACO_NEXUS_2_CHROME_PATH") or shutil.which("chrome")
    if not chrome or not shutil.which("node"):
        return False
    result = subprocess.run(["npm", "root", "-g"], capture_output=True, text=True, check=False)
    modules = os.environ.get("DANACO_NEXUS_2_PLAYWRIGHT_MODULES") or result.stdout.strip()
    return (Path(modules) / "playwright").is_dir()


def pytest_configure(config: pytest.Config) -> None:
    config.addinivalue_line("markers", "browser: test wymaga chrome, node i Playwright")


def pytest_collection_modifyitems(items: list[pytest.Item]) -> None:
    if _chrome_available():
        return
    skip = pytest.mark.skip(reason="Brak chrome, node albo Playwright w środowisku")
    for item in items:
        if "browser" in item.keywords:
            item.add_marker(skip)


@pytest.fixture
def page_factory(tmp_path: Path) -> Callable[..., str]:
    def make(width: int = 320, height: int = 180, duration_ms: int = 1000) -> str:
        return write_page(tmp_path, width, height, duration_ms)

    return make

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
