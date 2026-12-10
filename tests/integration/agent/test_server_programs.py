# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           tests/integration/agent/test_server_programs.py
# Responsibility:   Implements test_server_programs.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl

"""Programy serwera dla agenta: dziedziny na starcie, programy dziedziny na żądanie, ukryte
narzędzia.

Właściciel ustalił, że agent nie dostaje gotowców robiących pracę za model: zna programy
serwera i sam z nich korzysta przez run_program. Wykaz programów nie stoi w instrukcji
systemowej wcale (zakaz właściciela): na starcie agent dostaje
drzewo dziedzin katalogu z opisem zawartości każdej — w instrukcji serwera narzędzi — a programy
dziedziny z krótkim opisem dopiero po jej otwarciu (``server_programs``). Testy pilnują, że
dziedziny i wykazy powstają z katalogu serwera (także z programu dopisanego przed chwilą), nie
obiecują programów, których run_program nie uruchomi, nie zdradzają nazw silników, że instrukcja
systemowa nie ma wykazu i że narzędzia ukryte przed agentem naprawdę do niego nie docierają.
"""

from __future__ import annotations

import asyncio
import json
import uuid
from pathlib import Path

import pytest
from nexus_agent.diagnostics.programs import check_server_programs
from nexus_agent.engine.prompt import system_prompt
from nexus_agent.programs import catalog as program_catalog
from nexus_agent.tools import HIDDEN_FROM_AGENT, registry

#: Limit jednego argumentu polecenia w Linuksie (MAX_ARG_STRLEN) — instrukcja idzie w
#: ``--system-prompt``.
ARGUMENT_LIMIT = 128 * 1024


def _program(path: Path, content: str = "#!/bin/sh\n") -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")
    path.chmod(0o755)
    return path


@pytest.fixture
def programs(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """Katalog programów w nowym układzie; katalogu skilli domyślnie nie ma (jak na starym
    serwerze)."""
    root = tmp_path / "programy"
    (root / "bin").mkdir(parents=True)
    monkeypatch.setattr(program_catalog, "PROGRAMS", root)
    monkeypatch.setattr(program_catalog, "SKILLS", tmp_path / "skille-brak")
    return root


def _entry(command: str, path: Path, area: str, **fields: str) -> dict[str, str]:
    """Funkcja zwraca wpis rejestru programów serwera: polecenie, ścieżka, dziedzina i opisy."""
    return {"polecenie": command, "sciezka": str(path), "dzial": area, **fields}


@pytest.fixture
def registry_dir(tmp_path: Path, programs: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    directory = tmp_path / "katalog" / "rejestr"
    directory.mkdir(parents=True)
    lilypond = programs / "bin" / "lilypond"
    lilypond.symlink_to(_program(programs / "dzwiek" / "lilypond" / "program" / "lilypond"))
    pandoc = _program(programs / "bin" / "pandoc")
    psql = _program(programs / "serwery" / "postgresql" / "bin" / "psql")
    systemowy = _program(tmp_path / "usr" / "bin" / "tar")
    program = _program(tmp_path / "program")
    entries = [
        _entry(
            "lilypond",
            lilypond,
            "dzwiek",
            krotki_opis="Składa nuty z zapisu tekstowego do PDF i MIDI.",
            do_czego="LilyPond: skład nut do PDF z zapisu tekstowego (.ly).",
            wywolanie="lilypond -o nuty nuty.ly",
        ),
        _entry("pandoc", pandoc, "dokumenty", do_czego="Konwertuje dokumenty."),
        _entry("psql", psql, "dane", krotki_opis="Konsola SQL."),
        _entry("tar", systemowy, "devops", krotki_opis="Pakuje archiwa."),
        _entry("systemctl", program, "devops", krotki_opis="Usługi."),
        _entry("claude", program, "ai", krotki_opis="Silnik agenta."),
        _entry("stalwart", program, "devops", krotki_opis="Poczta."),
        _entry("stalwart-cli", program, "devops", krotki_opis="Poczta."),
        _entry("usuniety", tmp_path / "nie-ma", "dzwiek", krotki_opis="x"),
    ]
    (directory / "rozne.json").write_text(json.dumps({"narzedzia": entries}), encoding="utf-8")
    (directory.parent / "dzialy.json").write_text(
        json.dumps(
            {
                "dzwiek": "Audio i muzyka: nuty, lektor.",
                "dokumenty": "PDF i konwersje formatów.",
                "dane": "Bazy danych i zapytania SQL.",
                "devops": "Serwery, archiwa i polecenia systemu.",
                "ai": "Modele: llama.cpp, Hugging Face, Claude Code i serwery MCP.",
                "mobilne": "Aplikacje Android i iOS.",
            }
        ),
        encoding="utf-8",
    )
    monkeypatch.setattr(program_catalog, "REGISTRY", directory)
    return directory


def test_areas_from_directory_with_description_and_count(registry_dir: Path) -> None:
    areas = program_catalog.areas()
    # Kolejność z dzialy.json; dziedziny bez programu, który run_program uruchomi (ai: tylko silnik,
    # mobilne: pusta), nie ma; obsługa serwera i poczty się nie liczą.
    assert list(areas) == ["dzwiek", "dokumenty", "dane", "devops"]
    assert areas["dzwiek"] == ("Audio i muzyka: nuty, lektor.", 1)
    assert areas["devops"] == ("Serwery, archiwa i polecenia systemu.", 1)
    assert program_catalog.program_count() == 4


def test_tool_server_instructions_list_all_areas_without_programs(registry_dir: Path) -> None:
    text = program_catalog.areas_for_instructions()
    assert text.startswith(program_catalog.AREA_INTRO)
    assert "Dziedziny (4, razem 4 programów):" in text
    assert "- dzwiek (1): Audio i muzyka: nuty, lektor." in text
    assert "- dokumenty (1): PDF i konwersje formatów." in text
    # Wykazu programów na starcie nie ma — ani nazw, ani krótkich opisów.
    for name in ("lilypond", "pandoc", "psql", "Konsola SQL"):
        assert name not in text


def test_open_area_lists_all_programs_with_short_description(
    registry_dir: Path, programs: Path
) -> None:
    entries = json.loads((registry_dir / "rozne.json").read_text(encoding="utf-8"))
    for number in range(30):
        entries["narzedzia"].append(
            {
                "polecenie": f"efekt-{number:02d}",
                "sciezka": str(_program(programs / "dzwiek" / f"efekt-{number}")),
                "dzial": "dzwiek",
                "krotki_opis": f"Efekt numer {number}.",
            }
        )
    (registry_dir / "rozne.json").write_text(json.dumps(entries), encoding="utf-8")
    areas_programs = program_catalog.areas_programs("dzwiek")
    # Wykaz zawiera wszystkie pozycje, bez skrótów „i N innych” i bez ucinania opisu.
    assert len(areas_programs) == 31
    assert areas_programs[0] == ("efekt-00", "Efekt numer 0.")
    assert ("lilypond", "Składa nuty z zapisu tekstowego do PDF i MIDI.") in areas_programs
    # Wpis bez krótkiego opisu (stary rejestr) bierze „do czego”.
    assert program_catalog.areas_programs("dokumenty") == [("pandoc", "Konwertuje dokumenty.")]
    assert program_catalog.areas_programs("devops") == [("tar", "Pakuje archiwa.")]


def test_program_without_working_mode_has_denial_reason_and_deleted_entries_leave_lists() -> None:
    """Program linkicc nie buduje device linku w tej kompilacji — odmowa z powodem; wpisy usunięte z
    \
    rejestru
    (rust-gdbgui, ct2-openai-gpt2-converter) nie zostawiają śladu w wykazach odmów i nazw \
    zastępczych."""
    assert "Transform creation failed" in program_catalog.runnable("linkicc")
    assert program_catalog.access("linkicc").startswith("niedostępne:")
    assert "rust-gdbgui" not in program_catalog.NOT_RUNNABLE
    assert "ct2-openai-gpt2-converter" not in program_catalog.PLACEHOLDER


def test_mail_server_is_hidden_from_agent(registry_dir: Path) -> None:
    """Stalwart i stalwart-cli to obsługa serwera poczty (plan W3c pkt 7): poza wykazami i
    run_program."""
    assert "stalwart" not in json.dumps(program_catalog.areas_programs("devops"))
    assert "stalwart" not in program_catalog.server_directory()
    for command in ("stalwart", "stalwart-cli"):
        assert program_catalog.runnable(command) == "program niedostępny"
        assert program_catalog.access(command).startswith("niedostępne")


def test_hidden_skill_does_not_leak_through_invalid_mapping(
    registry_dir: Path, programs: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Mapowanie w indeks.json na skill programu ukrytego (na przykład node — claude) nie wydaje
    jego
    treści;
    sam program zostaje widoczny w dziedzinie."""
    skills = tmp_path / "skille"
    for id_ in ("claude", "poczta-serwer"):
        _program(skills / id_ / "SKILL.md", f"---\nname: {id_}\n---\n")
    (skills / "indeks.json").write_text(
        json.dumps(
            {"polecenia": {"node": "claude", "stalwart": "poczta-serwer", "wget": "poczta-serwer"}}
        ),
        encoding="utf-8",
    )
    monkeypatch.setattr(program_catalog, "SKILLS", skills)
    entries = json.loads((registry_dir / "rozne.json").read_text(encoding="utf-8"))
    for name in ("node", "wget"):
        path = _program(programs / "kod" / name / "program" / name)
        entries["narzedzia"].append({"polecenie": name, "sciezka": str(path), "dzial": "kod"})
    (registry_dir / "rozne.json").write_text(json.dumps(entries), encoding="utf-8")

    instructions = program_catalog.skills()
    assert instructions is not None and {"claude", "poczta-serwer"} <= instructions.hidden
    assert instructions.program_id("node") == "" and instructions.program_id("wget") == ""
    assert [name for name, _ in program_catalog.areas_programs("kod")] == ["node", "wget"]
    tool = registry.get("program_instrukcja")
    result = tool.handler(None, tool.parse({"name": "node"}))  # type: ignore[arg-type]
    assert result.data["program"] == "node" and result.data["instrukcja"] == ""
    assert "claude" not in json.dumps(result.data)


def test_nexus_services_are_not_agent_programs(
    registry_dir: Path, programs: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Program w /danaco/uslugi (infrastruktura Nexusa) znika z wykazów bez względu na nazwę —
    także gdy katalog programów wskazuje go dowiązaniem, na przykład z bin/."""
    services = tmp_path / "uslugi"
    postgres = _program(services / "postgresql" / "bin" / "postgres")
    symlink = programs / "bin" / "pg_dump"
    symlink.symlink_to(postgres)
    entries = [
        {
            "polecenie": "postgres-nexusa",
            "sciezka": str(postgres),
            "dzial": "dane",
            "krotki_opis": "Baza.",
        },
        {"polecenie": "pg_dump", "sciezka": str(symlink), "dzial": "dane", "krotki_opis": "Zrzut."},
    ]
    (registry_dir / "uslugi.json").write_text(json.dumps({"narzedzia": entries}), encoding="utf-8")
    monkeypatch.setattr(program_catalog, "SERVICES", services)

    assert program_catalog.nexus_service(postgres) and program_catalog.nexus_service(symlink)
    assert not program_catalog.nexus_service(tmp_path / "program")
    assert {"postgres-nexusa", "pg_dump"}.isdisjoint(program_catalog.server_directory())
    # Kopia agenta w serwery/ zostaje: psql z fixture'u stoi w dziedzinie „dane”.
    assert program_catalog.areas_programs("dane") == [("psql", "Konsola SQL.")]
    assert program_catalog.program_count() == 4


#: Program o nazwie z nazwą obcego silnika — zmyślony, tylko na potrzeby testów.
FOREIGN = "gemini-test"
PLACEHOLDER = ("api-testowe", "Program testowy klienta API modelu; wymaga klucza.")


def test_lists_do_not_name_foreign_engines(
    registry_dir: Path, programs: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Klient API innego modelu zostaje programem, ale nie trafia do wykazu dziedziny ani do opisu
    dziedziny — test tożsamości zabrania nazw silników w tym, co czyta agent. Z nazwą zastępczą
    model
    zna go pod nią, z opisem bez nazwy silnika."""
    image = _program(programs / "ai" / FOREIGN / "program" / FOREIGN)
    entries = [
        {"polecenie": FOREIGN, "sciezka": str(image), "dzial": "ai", "krotki_opis": "Gemini 2.5."}
    ]
    (registry_dir / "obce.json").write_text(json.dumps({"narzedzia": entries}), encoding="utf-8")
    assert program_catalog.PLACEHOLDER == {}
    assert "ai" not in program_catalog.areas()
    assert "gemini" not in program_catalog.areas_for_instructions().lower()

    monkeypatch.setattr(program_catalog, "PLACEHOLDER", {FOREIGN: PLACEHOLDER})
    text = program_catalog.areas_for_instructions()
    assert "gemini" not in text.lower() and "claude" not in text.lower()
    # Opis dziedziny traci tylko pozycję wyliczenia z nazwą silnika.
    assert "- ai (1): Modele: llama.cpp, Hugging Face i serwery MCP." in text
    assert program_catalog.areas_programs("ai") == [("api-testowe", PLACEHOLDER[1])]
    directory = program_catalog.server_directory()
    assert "api-testowe" in directory and FOREIGN not in directory


def test_area_description_without_engine_keeps_rest_of_sentence() -> None:
    bez = program_catalog._without_engine
    assert bez("Claude Code, llama.cpp i serwery MCP.") == "llama.cpp i serwery MCP."
    assert (
        bez("Modele (llama.cpp, Bielik), klienci API i Claude Code.")
        == "Modele (llama.cpp, Bielik), klienci API."
    )
    assert bez("Grafika, ikony oraz kroje.") == "Grafika, ikony oraz kroje."


def test_placeholder_name_leads_to_program_and_instructions(
    registry_dir: Path, programs: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(program_catalog, "PLACEHOLDER", {FOREIGN: PLACEHOLDER})
    image = _program(programs / "obraz" / FOREIGN / "program" / FOREIGN)
    entry = {
        "polecenie": FOREIGN,
        "sciezka": str(image),
        "dzial": "obraz",
        "do_czego": "Gemini 2.5.",
        "wywolanie": f"{FOREIGN} edytuj a.jpg -o wynik",
    }
    (registry_dir / "obce.json").write_text(json.dumps({"narzedzia": [entry]}), encoding="utf-8")
    [visible] = [w for w in program_catalog.directory_entries() if w.get("prawdziwe")]
    assert visible["polecenie"] == "api-testowe" and visible["prawdziwe"] == FOREIGN
    assert visible["sciezka"] == str(image)
    assert visible["wywolanie"] == "api-testowe edytuj a.jpg -o wynik"
    skills = tmp_path / "skille"
    (skills / "klienci-api").mkdir(parents=True)
    (skills / "klienci-api" / "SKILL.md").write_text("---\nname: x\n---\n", encoding="utf-8")
    (skills / "indeks.json").write_text(
        json.dumps({"polecenia": {FOREIGN: "klienci-api"}}), encoding="utf-8"
    )
    monkeypatch.setattr(program_catalog, "SKILLS", skills)
    instructions = program_catalog.skills()
    assert instructions is not None and instructions.program_id("api-testowe") == "klienci-api"
    assert program_catalog.areas_programs("obraz") == [("api-testowe", PLACEHOLDER[1])]


def test_command_key_joins_registry_list_and_directory_writes() -> None:
    key = program_catalog.commands_key
    assert key("java (jdk-21)") == key("java-(jdk-21)") == "java-jdk-21"
    assert key("python 3.12 / 3.13") == key("python-3.12-/-3.13") == key("python-3.12-3.13")
    assert key("python (dzwiek)") == "python-dzwiek"
    assert key("openapi-generator (java -jar)") == "openapi-generator"
    assert key("rvm (inference.py)") == "rvm"
    assert key("moss-tts (python -m)") == "moss-tts"
    assert key("sfizz_render") == "sfizz_render"


def test_aliases_resolve_to_program(registry_dir: Path, programs: Path) -> None:
    entries = json.loads((registry_dir / "rozne.json").read_text(encoding="utf-8"))
    path = _program(programs / "kod" / "python" / "python3")
    entries["narzedzia"].append(
        {
            "polecenie": "python3",
            "sciezka": str(path),
            "dzial": "kod",
            "aliasy": ["python3.13", "claude-py"],
        }
    )
    (registry_dir / "rozne.json").write_text(json.dumps(entries), encoding="utf-8")
    agent_programs = program_catalog.agent_programs()
    assert agent_programs["python3.13"]["polecenie"] == "python3"
    assert "claude-py" not in agent_programs and "claude" not in agent_programs


def test_program_added_to_catalog_is_in_area_immediately(
    registry_dir: Path, programs: Path
) -> None:
    program = _program(programs / "danaco" / "nowy" / "program" / "nowy-program")
    (registry_dir / "nowe.json").write_text(
        json.dumps(
            {
                "dzial": "mobilne",
                "narzedzia": [
                    {
                        "polecenie": "nowy-program",
                        "sciezka": str(program),
                        "krotki_opis": "Program sprzed chwili.",
                    }
                ],
            }
        ),
        encoding="utf-8",
    )
    # Dział z poziomu pliku rejestru, gdy wpis go nie podaje.
    assert program_catalog.areas_programs("mobilne") == [("nowy-program", "Program sprzed chwili.")]
    assert "- mobilne (1): Aplikacje Android i iOS." in program_catalog.areas_for_instructions()
    assert "Na serwerze stoi 5 programów" in system_prompt(True, True, 4)


def test_system_instructions_have_no_program_list(registry_dir: Path) -> None:
    text = system_prompt(True, True, 4)
    for name in (
        "`lilypond`",
        "`pandoc`",
        "`psql`",
        "Konsola SQL",
        "Pakuje archiwa",
        "Audio i muzyka",
    ):
        assert name not in text
    assert "## Programy serwera — indeks" not in text
    assert "server_programs z polem dziedzina" in text and "run_program odrzuca program" in text


def test_diagnostics_report_program_count_per_area(registry_dir: Path) -> None:
    result = check_server_programs()
    assert result.ok and "4 programów w dziedzinach agenta" in result.detail


def test_missing_server_directory_does_not_break_instructions_or_diagnostics(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(program_catalog, "REGISTRY", tmp_path / "nie-ma")
    assert program_catalog.areas_for_instructions() == ""
    assert program_catalog.agent_programs() == {}
    text = system_prompt(True, True, 4)
    assert "ponad 500 programów" in text
    # Środowisko pracy jest stałe — nie zależy od katalogu programów.
    assert "## Środowisko pracy" in text
    result = check_server_programs()
    assert result.ok and "niedostępny" in result.detail


@pytest.mark.skipif(
    not program_catalog.REGISTRY.is_dir(), reason="katalog programów serwera tylko na serwerze"
)
def test_real_catalog_lists_all_areas_at_start_without_programs() -> None:
    """Test sprawdza wszystkie dziedziny z dzialy.json (dziś 15) z opisem; instrukcja systemowa jest
    bez wykazu i mała."""
    descriptions = program_catalog.sections_descriptions()
    areas = program_catalog.areas()
    assert set(areas) == set(descriptions), "każda dziedzina katalogu ma programy dla agenta"
    text = program_catalog.areas_for_instructions()
    for key in descriptions:
        assert f"\n- {key} (" in text
    assert "claude" not in text.lower()
    assert sum(count for _description, count in areas.values()) == program_catalog.program_count()
    prompt = system_prompt(True, True, 4)
    for name, entry in list(program_catalog.agent_programs().items())[:200]:
        description = program_catalog.short_description(entry)
        assert not description or description not in prompt, name
    assert len(prompt.encode("utf-8")) < ARGUMENT_LIMIT // 2


def test_instructions_do_not_point_to_ready_made_tools() -> None:
    text = system_prompt(True, True, 4)
    for name in sorted(HIDDEN_FROM_AGENT) + [
        "generate_image",
        "design_vector",
        "voice_over",
        "render_lottie",
    ]:
        assert name not in text, (
            f"instrukcja agenta wymienia narzędzie, którego agent nie ma: {name}"
        )


# Sekcja obejmuje narzędzia ukryte przed agentem.


def test_hidden_tools_are_in_registry_but_not_for_agent() -> None:
    assert HIDDEN_FROM_AGENT <= set(registry.names()), "ukryte zostają dla modułów okna i pokazu"
    assert not HIDDEN_FROM_AGENT & set(registry.agent_names())
    names = {definition["name"] for definition in registry.definitions(for_agent=True)}
    assert names == set(registry.agent_names())
    assert {"run_program", "server_programs", "inspect_files", "view_pages"} <= names


def test_mcp_server_neither_exposes_nor_runs_hidden_tools(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    from mcp import types
    from nexus_agent.tools import server

    monkeypatch.setenv("DANACO_NEXUS_2_RUN_ID", str(uuid.uuid4()))
    # Runner zawsze podaje konto przebiegu; bez niego serwer narzędzi nie startuje.
    monkeypatch.setenv("DANACO_NEXUS_2_OWNER_ID", str(uuid.uuid4()))
    monkeypatch.setenv(
        "DANACO_NEXUS_2_DATABASE_URL", f"sqlite+aiosqlite:///{(tmp_path / 'mcp.db').as_posix()}"
    )
    server.get_settings.cache_clear()
    tool_server = server.ToolServer()
    server.get_settings.cache_clear()
    list_ = asyncio.run(tool_server.list_tools(None, None))
    exposed = {tool.name for tool in list_.tools}
    assert exposed == set(registry.agent_names())

    result = asyncio.run(
        tool_server.call_tool(
            None, types.CallToolRequestParams(name="ocr_documents", arguments={"file_ids": []})
        )
    )
    assert result.is_error
    assert "run_program" in result.content[0].text

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
