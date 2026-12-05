# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/agent-domain/src/nexus_agent/tools/image_upscale.py
# Responsibility:   Implements image_upscale.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl

"""Powiększanie obrazów modelem Real-ESRGAN (narzędzie ``upscale_image``)."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any, Literal

from PIL import Image
from pydantic import Field

from nexus_agent.tools.base import (
    OutputFile,
    ToolContext,
    ToolError,
    ToolInput,
    ToolResult,
    image_preview,
    registry,
)
from nexus_agent.tools.common import file_kind, open_image, unique_name, with_suffix


class UpscaleInput(ToolInput):
    file_ids: list[str] = Field(min_length=1, max_length=30, description="Obrazy do powiększenia.")
    scale: Literal[2, 3, 4] = Field(4, description="Krotność powiększenia.")
    model: Literal["photo", "anime"] = Field(
        "photo", description="photo: zdjęcia; anime: grafika/rysunki."
    )


@registry.register(
    "upscale_image",
    """Powiększa zdjęcie i dorysowuje szczegóły, zamiast rozmywać piksele.
Małe, rozmyte albo mocno skompresowane zdjęcie zyskuje rozdzielczość do druku i na duży ekran
(Real-ESRGAN; przy dużych plikach liczenie trwa kilka minut).""",
    UpscaleInput,
)
def upscale_image(ctx: ToolContext, args: UpscaleInput) -> ToolResult:
    root = ctx.settings.realesrgan_dir
    executable = root / "realesrgan-ncnn-vulkan"
    if not executable.is_file():
        raise ToolError("Real-ESRGAN nie jest dostępny w środowisku narzędzi.")
    if args.model == "photo":
        model = "realesrgan-x4plus"
        native_scale = 4
    else:
        model = f"realesr-animevideov3-x{args.scale}"
        native_scale = args.scale
    used: set[str] = set()
    outputs: list[OutputFile] = []
    previews: list[bytes] = []
    for file_id in args.file_ids:
        ctx.check_cancelled()
        file = ctx.file(file_id)
        result = _upscale_file(ctx, args, file, executable, model, native_scale)
        target = ctx.output_path(
            unique_name(with_suffix(file.name, ".png", f"_x{args.scale}"), used)
        )
        result.save(target, optimize=True)
        outputs.append(OutputFile(target, target.name, f"Powiększenie ×{args.scale} {file.name}"))
        if len(previews) < 3:
            previews.append(image_preview(result, 1280))
    return ToolResult(
        {"outputs": [f.name for f in outputs], "model": model},
        f"Powiększono obrazy: {len(outputs)}",
        images=previews,
        files=outputs,
    )


def _upscale_file(
    ctx: ToolContext, args: UpscaleInput, file: Any, executable: Path, model: str, native_scale: int
) -> Image.Image:
    """Powiększa jeden obraz programem Real-ESRGAN i sprowadza go do żądanej krotności."""
    if file_kind(file) != "image":
        raise ToolError(f"{file.name} nie jest obrazem.")
    source = open_image(file.path).convert("RGB")
    if source.width * source.height > 12_000_000:
        raise ToolError(
            f"{file.name}: obraz jest już duży ({source.width}×{source.height}); "
            "powiększanie AI ma sens dla obrazów do ok. 12 Mpx."
        )
    staged = ctx.output_path("input.png")
    source.save(staged)
    produced = staged.with_name("output.png")
    ctx.progress(f"Real-ESRGAN: {file.name}")
    ctx.run_command(
        [
            str(executable),
            "-i",
            str(staged),
            "-o",
            str(produced),
            "-n",
            model,
            "-s",
            str(native_scale),
            "-m",
            str(ctx.settings.realesrgan_dir / "models"),
            "-f",
            "png",
        ],
        timeout=3600,
        env={**os.environ, "VK_ICD_FILENAMES": _lavapipe_icd()},
    )
    result = Image.open(produced)
    if native_scale != args.scale:
        result = result.resize(
            (source.width * args.scale, source.height * args.scale), Image.Resampling.LANCZOS
        )
    return result


def _lavapipe_icd() -> str:
    """Sterownik Vulkan na CPU (lavapipe) – serwer nie ma karty graficznej."""
    for candidate in (
        "/usr/share/vulkan/icd.d/lvp_icd.json",
        "/usr/share/vulkan/icd.d/lvp_icd.x86_64.json",
    ):
        if Path(candidate).is_file():
            return candidate
    return os.environ.get("VK_ICD_FILENAMES", "")

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
