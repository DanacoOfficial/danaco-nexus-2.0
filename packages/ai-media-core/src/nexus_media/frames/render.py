# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/ai-media-core/src/nexus_media/frames/render.py
# Responsibility:   Implements render.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Render klatek strony HTML: uruchomienie renderer.mjs i znacznik gotowości."""

from __future__ import annotations

import json
import os
import subprocess
import time
from importlib import resources
from pathlib import Path
from typing import Any

from pydantic import BaseModel, ConfigDict, Field

from .chrome import (
    CHROME_ENV,
    NODE_ENV,
    find_playwright_modules,
    find_program,
    verify_chrome,
)
from .errors import FrameRenderError, PageProtocolError, RenderEnvironmentError
from .protocol import FRAME_NAME_DIGITS, READY_MARKER_NAME


class FrameRenderRequest(BaseModel):
    """Klasa przechowuje zlecenie renderu: adres strony, wymiary, liczbę klatek na sekundę i liczbę
    stron."""

    model_config = ConfigDict(frozen=True)

    page_url: str = Field(min_length=1)
    output_dir: Path
    width: int = Field(gt=0)
    height: int = Field(gt=0)
    fps: int = Field(default=60, gt=0, le=240)
    device_scale: float = Field(default=1.0, gt=0)
    workers: int = Field(default=6, ge=1, le=32)
    start_seconds: float = Field(default=0.0, ge=0)
    end_seconds: float | None = Field(default=None, gt=0)
    ready_timeout_seconds: float = Field(default=90.0, gt=0)
    run_timeout_seconds: float = Field(default=3600.0, gt=0)


class FrameRenderResult(BaseModel):
    """Klasa przechowuje wynik renderu, który zapisuje się także w znaczniku `ready` katalogu
    klatek."""

    frames: int
    first_frame: int
    fps: int
    width: int
    height: int
    duration_ms: float
    chrome_version: str
    elapsed_seconds: float
    page_url: str


def _node_config(request: FrameRenderRequest, mode: str, chrome: str) -> dict[str, Any]:
    return {
        "mode": mode,
        "chrome": chrome,
        "url": request.page_url,
        "width": request.width,
        "height": request.height,
        "scale": request.device_scale,
        "fps": request.fps,
        "workers": request.workers,
        "startSeconds": request.start_seconds,
        "endSeconds": request.end_seconds,
        "readyTimeoutMs": int(request.ready_timeout_seconds * 1000),
        "outputDir": str(request.output_dir),
        "digits": FRAME_NAME_DIGITS,
    }


def _run_renderer(request: FrameRenderRequest, mode: str) -> dict[str, Any]:
    node = find_program(NODE_ENV, "node")
    chrome = find_program(CHROME_ENV, "chrome")
    verify_chrome(chrome)
    script = resources.files("nexus_media.frames").joinpath("renderer.mjs")
    environment = {**os.environ, "NODE_PATH": find_playwright_modules(node)}
    try:
        with resources.as_file(script) as script_path:
            # Reguła Django bierze parametr `request` za żądanie HTTP; tu jest to model zadania renderu.
            # Program i argumenty są stałe, a konfiguracja idzie na stdin bez powłoki.
            # nosemgrep: subprocess-injection .
            completed = subprocess.run(
                [node, str(script_path)],
                input=json.dumps(_node_config(request, mode, chrome)),
                capture_output=True,
                text=True,
                check=False,
                env=environment,
                timeout=request.run_timeout_seconds,
            )
    except subprocess.TimeoutExpired as error:
        raise FrameRenderError("Render klatek przekroczył limit czasu.") from error
    if completed.returncode != 0:
        raise PageProtocolError(_error_text(completed.stderr))
    try:
        return dict(json.loads(completed.stdout.strip().splitlines()[-1]))
    except (IndexError, json.JSONDecodeError) as error:
        raise FrameRenderError("Renderer nie zwrócił wyniku.") from error


def _error_text(stderr: str) -> str:
    lines = [line for line in stderr.strip().splitlines() if line.startswith("{")]
    if lines:
        try:
            return "; ".join(json.loads(lines[-1])["errors"])
        except (json.JSONDecodeError, KeyError, TypeError):
            pass
    return stderr.strip() or "Renderer zakończył się błędem."


def read_page_plan(request: FrameRenderRequest) -> Any:
    """Zwraca `window.__plan` strony po sygnale gotowości."""
    return _run_renderer(request, "plan")["plan"]


def _ready_marker(request: FrameRenderRequest) -> Path:
    return request.output_dir / READY_MARKER_NAME


def _prepare_output_dir(request: FrameRenderRequest) -> None:
    if request.output_dir.exists() and not request.output_dir.is_dir():
        raise RenderEnvironmentError(f"{request.output_dir} nie jest katalogiem.")
    request.output_dir.mkdir(parents=True, exist_ok=True)
    marker = _ready_marker(request)
    if marker.exists():
        marker.unlink()


def render_frames(request: FrameRenderRequest) -> FrameRenderResult:
    """Renderuje klatki PNG strony i po ich zapisaniu tworzy znacznik `ready`."""
    _prepare_output_dir(request)
    started = time.monotonic()
    outcome = _run_renderer(request, "render")
    result = FrameRenderResult(
        frames=outcome["frames"],
        first_frame=outcome["first"],
        fps=request.fps,
        width=request.width,
        height=request.height,
        duration_ms=outcome["durationMs"],
        chrome_version=outcome["browserVersion"],
        elapsed_seconds=round(time.monotonic() - started, 3),
        page_url=request.page_url,
    )
    temporary = request.output_dir / f".{READY_MARKER_NAME}.tmp"
    temporary.write_text(result.model_dump_json(), encoding="utf-8")
    temporary.replace(_ready_marker(request))
    return result

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
