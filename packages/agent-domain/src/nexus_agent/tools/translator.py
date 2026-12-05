# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/agent-domain/src/nexus_agent/tools/translator.py
# Responsibility:   Implements translator.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl

"""Narzędzie Tłumacza: tłumaczenie dokumentów DOCX, PPTX, PDF, TXT i MD z zachowaniem układu."""

from __future__ import annotations

from pathlib import Path

from pydantic import Field

from nexus_agent.creative import translation, translation_engine
from nexus_agent.creative.translation_engine import (
    STYLES,
    ClaudeTranslator,
    Translate,
    TranslationError,
)
from nexus_agent.tools.base import (
    OutputFile,
    ToolContext,
    ToolError,
    ToolInput,
    ToolResult,
    registry,
)
from nexus_agent.tools.common import with_suffix


class TranslateDocumentInput(ToolInput):
    file_id: str = Field(description="Dokument: DOCX, PPTX, PDF (z tekstem cyfrowym), TXT albo MD.")
    target_language: str = Field(
        description="Kod języka docelowego ISO 639-1, np. 'en', 'de', 'uk'."
    )
    source_language: str = Field("auto", description="Kod języka źródłowego albo 'auto'.")
    style: str = Field("neutralny", description=f"Styl tłumaczenia: {', '.join(STYLES)}.")
    glossary: str = Field(
        "", max_length=4000, description="Opcjonalny słowniczek, np. 'umowa = agreement'."
    )


def make_translator(ctx: ToolContext, args: TranslateDocumentInput) -> Translate:
    """Tłumacz segmentów: Claude Code CLI uruchamiany z przerywaniem po anulowaniu zadania."""

    def runner(command: list[str], env: dict[str, str], cwd: Path) -> str:
        return ctx.run_command(
            command, timeout=ctx.settings.translate_timeout_s, cwd=cwd, env=env
        ).stdout

    return ClaudeTranslator(
        ctx.settings,
        args.target_language,
        args.source_language,
        args.style,
        args.glossary,
        runner=runner,
        progress=ctx.progress,
    )


@registry.register(
    "translate_document",
    """Tłumaczy dokument na inny język i zostawia układ na miejscu.
Tabele, nagłówki i numeracja nie rozjeżdżają się. Obsługuje DOCX (akapity, tabele, nagłówki,
stopki, pola tekstowe), PPTX (slajdy, tabele, notatki), PDF z tekstem cyfrowym (tłumaczenie
w tych samych miejscach strony, grafika bez zmian), TXT i MD. Skany PDF najpierw przepuść przez
ocr_documents. Wynik to nowy plik w tym samym formacie.""",
    TranslateDocumentInput,
)
def translate_document(ctx: ToolContext, args: TranslateDocumentInput) -> ToolResult:
    file = ctx.file(args.file_id)
    try:
        target_code = translation_engine.check_language(args.target_language)
        translation_engine.check_language(args.source_language, allow_auto=True)
        translator = tlumaczenie_factory(ctx, args)
        target = ctx.output_path(with_suffix(file.name, file.suffix, f"_{target_code}"))
        ctx.progress(f"Tłumaczenie {file.name} na: {translation_engine.language_name(target_code)}")
        count = translation.translate_document(file.path, target, translator)
    except TranslationError as error:
        raise ToolError(str(error)) from error
    language = translation_engine.language_name(target_code)
    return ToolResult(
        {"output": target.name, "segments": count, "target_language": target_code},
        f"Przetłumaczono {file.name} na: {language} ({count} fragmentów)",
        files=[OutputFile(target, target.name, f"Tłumaczenie ({language}) – {file.name}")],
    )


# Funkcja tworzy tłumacza – w testach zastępuje ją atrapa.
tlumaczenie_factory = make_translator

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
