# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/agent-domain/tests/creative/test_segment_translation.py
# Responsibility:   Implements test_segment_translation.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-10
# License:          see the LICENSE file or https://www.danaco-group.pl

"""Tłumaczenie segmentów: języki, partie, polecenie, odczyt wyniku CLI i znaczniki fragmentów."""

from __future__ import annotations

import json
import subprocess
from pathlib import Path
from typing import Any

import pytest

from nexus_agent.config import Settings
from nexus_agent.creative import translation_engine as engine
from nexus_agent.creative.translation_engine import (
    FAILURE_MESSAGE,
    ClaudeTranslator,
    TranslationError,
    batches,
    build_prompt,
    check_language,
    decode_parts,
    distribute,
    encode_parts,
    language_name,
    parse_cli_output,
    translate_segments,
)


def _envelope(**fields: Any) -> str:
    return "wiersz dziennika\n" + json.dumps(fields, ensure_ascii=False)


def test_languages_and_checks() -> None:
    assert language_name(" DE ") == "niemiecki" and language_name("xx") == "xx"
    assert check_language("EN") == "en"
    assert check_language("", allow_auto=True) == "auto"
    with pytest.raises(TranslationError, match="Nieobsługiwany"):
        check_language("auto")


def test_batches_respect_size_and_count() -> None:
    assert batches(["aaaa", "bb", "cccc", "d"], max_chars=6) == [[0, 1], [2, 3]]
    assert batches(["a"] * 5, max_chars=100, max_items=2) == [[0, 1], [2, 3], [4]]
    assert batches([], max_chars=10) == []


def test_build_prompt_contains_languages_style_glossary_and_segments() -> None:
    prompt = build_prompt(
        ["Dzień dobry"], "en", "pl", "formalny", glossary="umowa = agreement"
    )
    assert "angielski (en)" in prompt and "polski (pl)" in prompt
    assert "stylu formalnego" in prompt and "umowa = agreement" in prompt
    assert '{"segments": ["Dzień dobry"]}' in prompt
    automatic = build_prompt(["x"], "de", "auto", "nieznany")
    assert "wykryj automatycznie" in automatic and "Słowniczek" not in automatic
    assert "wiernie i naturalnie" in automatic


def test_parse_cli_output_accepts_structured_and_fenced_results() -> None:
    structured = _envelope(
        structured_output={"translations": ["Hello"], "source_language": "pl"}
    )
    assert parse_cli_output(structured, 1) == (["Hello"], "pl")
    fenced = _envelope(result='```json\n{"translations": ["A", "B"]}\n```')
    assert parse_cli_output(fenced, 2) == (["A", "B"], "")


@pytest.mark.parametrize(
    ("stdout", "message"),
    [
        ("", "nieprawidłową"),
        ("nie json", "nieprawidłową"),
        (_envelope(is_error=True, result="limit konta"), FAILURE_MESSAGE),
        (_envelope(result="zwykły tekst"), "formacie JSON"),
        (_envelope(structured_output={"translations": [1]}), "niepełny"),
        (_envelope(structured_output={"translations": ["a"]}), "1 segmentów zamiast 2"),
    ],
)
def test_parse_cli_output_rejects_bad_answers(stdout: str, message: str) -> None:
    with pytest.raises(TranslationError, match=message):
        parse_cli_output(stdout, 2)


def test_translate_segments_skips_duplicates_and_non_letters_and_retries_singly() -> (
    None
):
    calls: list[list[str]] = []

    def translate(chunk: list[str]) -> list[str]:
        calls.append(chunk)
        if len(chunk) > 1:
            raise TranslationError("zła liczba segmentów")
        return [chunk[0].upper()]

    progress: list[str] = []
    result = translate_segments(
        ["ab", "123", "ab", "cd"], translate, max_chars=100, progress=progress.append
    )
    assert result == ["AB", "123", "AB", "CD"]
    assert calls == [["ab", "cd"], ["ab"], ["cd"]]
    assert progress == ["Tłumaczenie: partia 1 z 1"]

    def failing(_chunk: list[str]) -> list[str]:
        raise TranslationError("awaria")

    with pytest.raises(TranslationError, match="awaria"):
        translate_segments(["jedyny"], failing)


def test_parts_encoding_round_trip_and_fallback() -> None:
    assert encode_parts(["całość"]) == "całość"
    encoded = encode_parts(["Pogrubiony ", "zwykły"])
    assert encoded == "<1>Pogrubiony </1><2>zwykły</2>"
    assert decode_parts("<2>plain</2><1>Bold </1>", 2) == ["Bold ", "plain"]
    assert decode_parts("<1>a</1>", 1) == ["a"]
    assert decode_parts("<1>a</1>", 2) is None
    assert decode_parts("<1>a</1> luźny tekst <2>b</2>", 2) is None
    assert distribute("<1>a</1> zgubione", 3) == ["a zgubione", "", ""]
    assert distribute("<1>x</1><2>y</2>", 2) == ["x", "y"]


def _settings(tmp_path: Path) -> Settings:
    return Settings(data_dir=tmp_path / "data", translate_batch_chars=50)


def test_cli_translator_builds_command_and_remembers_language(tmp_path: Path) -> None:
    seen: list[tuple[list[str], Path]] = []

    def runner(command: list[str], env: dict[str, str], cwd: Path) -> str:
        seen.append((command, cwd))
        segments = json.loads(command[2].rsplit("Segmenty (JSON):\n", 1)[1])["segments"]
        return _envelope(
            structured_output={
                "translations": [f"EN:{s}" for s in segments],
                "source_language": "PL",
            }
        )

    progress: list[str] = []
    translator = ClaudeTranslator(
        _settings(tmp_path),
        "en",
        style="dziwny",
        glossary="g",
        runner=runner,
        progress=progress.append,
    )
    assert translator.style == "neutralny" and translator.source == "auto"
    assert translator(["Dzień dobry", "Do widzenia", "!!!"]) == [
        "EN:Dzień dobry",
        "EN:Do widzenia",
        "!!!",
    ]
    assert translator.detected == "pl"
    command, cwd = seen[0]
    assert (
        command[1] == "-p"
        and "--no-session-persistence" in command
        and "--json-schema" in command
    )
    assert command[command.index("--tools") + 1] == ""
    assert cwd.name == "tlumacz" and cwd.is_dir()
    assert progress and progress[0].startswith("Tłumaczenie: partia 1")


def test_default_runner_maps_process_failures(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    run = engine._default_runner(5)

    def completed(code: int, stdout: str, stderr: str = "") -> Any:
        return lambda *_a, **_k: subprocess.CompletedProcess([], code, stdout, stderr)

    monkeypatch.setattr(engine.subprocess, "run", completed(0, "wynik"))
    assert run(["claude"], {}, tmp_path) == "wynik"
    monkeypatch.setattr(engine.subprocess, "run", completed(1, "", "konto zablokowane"))
    with pytest.raises(TranslationError) as failure:
        run(["claude"], {}, tmp_path)
    assert str(failure.value) == FAILURE_MESSAGE and "konto" not in str(failure.value)
    monkeypatch.setattr(engine.subprocess, "run", completed(1, "częściowy wynik"))
    assert run(["claude"], {}, tmp_path) == "częściowy wynik"

    def timeout(*_args: Any, **_kwargs: Any) -> Any:
        raise subprocess.TimeoutExpired("claude", 5)

    monkeypatch.setattr(engine.subprocess, "run", timeout)
    with pytest.raises(TranslationError, match="5 s"):
        run(["claude"], {}, tmp_path)

    def missing(*_args: Any, **_kwargs: Any) -> Any:
        raise FileNotFoundError("/usr/bin/claude")

    monkeypatch.setattr(engine.subprocess, "run", missing)
    with pytest.raises(TranslationError) as hidden:
        run(["claude"], {}, tmp_path)
    assert "/usr/bin" not in str(hidden.value)


# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
