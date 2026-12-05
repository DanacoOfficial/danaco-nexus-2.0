# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/agent-domain/src/nexus_agent/tools/image_conversion.py
# Responsibility:   Implements image_conversion.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl

"""Narzędzia ImageMagick i konwersji obrazów do jednego pliku PDF."""

from __future__ import annotations

import re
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

MAGICK_ALLOWED = re.compile(
    r"^-(auto-level|auto-gamma|auto-orient|normalize|equalize|enhance|despeckle|strip|trim|"
    r"flip|flop|negate|grayscale|colorspace|brightness-contrast|level|modulate|gamma|sharpen|"
    r"unsharp|blur|gaussian-blur|resize|crop|rotate|deskew|contrast-stretch|sigmoidal-contrast|"
    r"white-balance|quality|density|units|background|flatten|extent|gravity|border|bordercolor|"
    r"threshold|monochrome|posterize|sepia-tone|vignette|shave|fuzz|median|noise|type|depth|"
    r"clahe|colors|dither|filter|interpolate|trim|repage|chop|fill|tint|colorize|channel|separate)$"
)


MAGICK_VALUE = re.compile(r"^[A-Za-z0-9.,:%x+\-#!<>@^ ]{1,40}$")


class MagickInput(ToolInput):
    file_id: str = Field(description="Obraz źródłowy.")
    arguments: list[str] = Field(
        min_length=1,
        max_length=40,
        description="Operacje ImageMagick, np. ['-auto-level', '-unsharp', '0x1'].",
    )
    output_format: Literal["jpg", "png", "webp", "tiff", "gif", "pdf"] = Field(
        "png", description="Format wyniku."
    )


@registry.register(
    "imagemagick",
    """Wykonuje na obrazie obróbkę, której nie obejmuje żadne inne narzędzie: przycięcie, \
obramowanie,
sepię, zmianę rozmiaru, korektę barw.
Operacje wykonuje ImageMagick (magick); dozwolone są tylko bezpieczne operatory, a ścieżki
dodawane są automatycznie.""",
    MagickInput,
)
def run_imagemagick(ctx: ToolContext, args: MagickInput) -> ToolResult:
    file = ctx.file(args.file_id)
    if file_kind(file) != "image":
        raise ToolError(f"{file.name} nie jest obrazem.")
    for argument in args.arguments:
        if argument[:1] in "-+" and not re.match(r"^[-+]?\d", argument):
            if not MAGICK_ALLOWED.match("-" + argument[1:]):
                raise ToolError(f"Operacja ImageMagick niedozwolona: {argument}")
        elif (
            not MAGICK_VALUE.match(argument)
            or argument.startswith("@")
            or re.match(r"^[A-Za-z]{2,}:", argument)
        ):
            raise ToolError(f"Niedozwolona wartość argumentu ImageMagick: {argument!r}")
    target = ctx.output_path(with_suffix(file.name, f".{args.output_format}", "_edytowany"))
    ctx.run_command(["magick", str(file.path), *args.arguments, str(target)], timeout=600)
    previews = [] if args.output_format == "pdf" else [image_preview(Image.open(target), 1024)]
    return ToolResult(
        {"output": target.name},
        f"ImageMagick: {file.name}",
        images=previews,
        files=[OutputFile(target, target.name, f"Obróbka ImageMagick {file.name}")],
    )


class ConvertImageInput(ToolInput):
    file_ids: list[str] = Field(min_length=1, max_length=200, description="Obrazy do konwersji.")
    target_format: Literal["jpg", "png", "webp", "tiff", "pdf", "bmp"] = Field(
        description="Format docelowy."
    )
    combine_into_one_pdf: bool = Field(
        False, description="Przy PDF: połącz wszystkie obrazy w jeden plik."
    )
    max_side: int | None = Field(
        None, ge=64, le=20000, description="Opcjonalne zmniejszenie dłuższego boku."
    )
    quality: int = Field(90, ge=40, le=100, description="Jakość JPEG/WEBP.")


@registry.register(
    "convert_images",
    """Zamienia obrazy na inny format i na życzenie składa je w jeden PDF.
Obsługuje JPG, PNG, WEBP, TIFF, BMP i PDF, a po drodze może zmniejszyć pliki.""",
    ConvertImageInput,
)
def convert_images(ctx: ToolContext, args: ConvertImageInput) -> ToolResult:
    used: set[str] = set()
    images: list[tuple[str, Image.Image]] = []
    for file_id in args.file_ids:
        file = ctx.file(file_id)
        if file_kind(file) != "image":
            raise ToolError(f"{file.name} nie jest obrazem.")
        image = open_image(file.path)
        if args.max_side:
            image.thumbnail((args.max_side, args.max_side), Image.Resampling.LANCZOS)
        images.append((file.name, image))
    outputs: list[OutputFile] = []
    if args.target_format == "pdf" and args.combine_into_one_pdf:
        target = ctx.output_path(with_suffix(images[0][0], ".pdf", "_polaczone"))
        rgb = [image.convert("RGB") for _, image in images]
        rgb[0].save(target, save_all=True, append_images=rgb[1:], resolution=150.0)
        outputs.append(OutputFile(target, target.name, "Obrazy połączone w PDF"))
    else:
        for name, image in images:
            target = ctx.output_path(unique_name(with_suffix(name, f".{args.target_format}"), used))
            params: dict[str, Any] = {}
            if args.target_format in {"jpg", "webp"}:
                image = image.convert("RGB")
                params["quality"] = args.quality
            elif args.target_format == "pdf":
                image = image.convert("RGB")
                params["resolution"] = 150.0
            image.save(target, **params)
            outputs.append(OutputFile(target, target.name, f"Konwersja {name}"))
    return ToolResult(
        {"outputs": [f.name for f in outputs]}, f"Skonwertowano: {len(outputs)}", files=outputs
    )

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
