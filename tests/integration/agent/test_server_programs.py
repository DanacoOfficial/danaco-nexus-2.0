"""Programy serwera dla agenta: dziedziny na starcie, programy dziedziny na żądanie, ukryte narzędzia.

Właściciel ustalił 28 września 2026, że agent nie dostaje gotowców robiących pracę za model:
zna programy serwera i sam z nich korzysta przez run_program. Od 3 października 2026 wykaz
programów nie stoi w instrukcji systemowej wcale (zakaz właściciela): na starcie agent dostaje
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

from nexus_agent.programs import catalog as program_catalog
from nexus_agent.engine.prompt import system_prompt
from nexus_agent.diagnostics.programs import check_server_programs
from nexus_agent.tools import UKRYTE_PRZED_AGENTEM, registry

#: Limit jednego argumentu polecenia w Linuksie (MAX_ARG_STRLEN) — instrukcja idzie w ``--system-prompt``.
LIMIT_ARGUMENTU = 128 * 1024


def _program(sciezka: Path, tresc: str = "#!/bin/sh\n") -> Path:
    sciezka.parent.mkdir(parents=True, exist_ok=True)
    sciezka.write_text(tresc, encoding="utf-8")
    sciezka.chmod(0o755)
    return sciezka


@pytest.fixture
def programy(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """Katalog programów w nowym układzie; katalogu skilli domyślnie nie ma (jak na starym serwerze)."""
    korzen = tmp_path / "programy"
    (korzen / "bin").mkdir(parents=True)
    monkeypatch.setattr(program_catalog, "PROGRAMY", korzen)
    monkeypatch.setattr(program_catalog, "SKILLE", tmp_path / "skille-brak")
    return korzen


@pytest.fixture
def rejestr(tmp_path: Path, programy: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    katalog = tmp_path / "katalog" / "rejestr"
    katalog.mkdir(parents=True)
    lilypond = programy / "bin" / "lilypond"
    lilypond.symlink_to(_program(programy / "dzwiek" / "lilypond" / "program" / "lilypond"))
    pandoc = _program(programy / "bin" / "pandoc")
    psql = _program(programy / "serwery" / "postgresql" / "bin" / "psql")
    systemowy = _program(tmp_path / "usr" / "bin" / "tar")
    program = _program(tmp_path / "program")
    wpisy = [
        {
            "polecenie": "lilypond",
            "sciezka": str(lilypond),
            "dzial": "dzwiek",
            "krotki_opis": "Składa nuty z zapisu tekstowego do PDF i MIDI.",
            "do_czego": "LilyPond: skład nut do PDF z zapisu tekstowego (.ly).",
            "wywolanie": "lilypond -o nuty nuty.ly",
        },
        {
            "polecenie": "pandoc",
            "sciezka": str(pandoc),
            "dzial": "dokumenty",
            "do_czego": "Konwertuje dokumenty.",
        },
        {"polecenie": "psql", "sciezka": str(psql), "dzial": "dane", "krotki_opis": "Konsola SQL."},
        {"polecenie": "tar", "sciezka": str(systemowy), "dzial": "devops", "krotki_opis": "Pakuje archiwa."},
        {"polecenie": "systemctl", "sciezka": str(program), "dzial": "devops", "krotki_opis": "Usługi."},
        {"polecenie": "claude", "sciezka": str(program), "dzial": "ai", "krotki_opis": "Silnik agenta."},
        {"polecenie": "stalwart", "sciezka": str(program), "dzial": "devops", "krotki_opis": "Poczta."},
        {"polecenie": "stalwart-cli", "sciezka": str(program), "dzial": "devops", "krotki_opis": "Poczta."},
        {"polecenie": "usuniety", "sciezka": str(tmp_path / "nie-ma"), "dzial": "dzwiek", "krotki_opis": "x"},
    ]
    (katalog / "rozne.json").write_text(json.dumps({"narzedzia": wpisy}), encoding="utf-8")
    (katalog.parent / "dzialy.json").write_text(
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
    monkeypatch.setattr(program_catalog, "REJESTR", katalog)
    return katalog


def test_dziedziny_z_katalogu_z_opisem_i_liczba(rejestr: Path) -> None:
    dziedziny = program_catalog.dziedziny()
    # Kolejność z dzialy.json; dziedziny bez programu, który run_program uruchomi (ai: tylko silnik,
    # mobilne: pusta), nie ma; obsługa serwera i poczty się nie liczą.
    assert list(dziedziny) == ["dzwiek", "dokumenty", "dane", "devops"]
    assert dziedziny["dzwiek"] == ("Audio i muzyka: nuty, lektor.", 1)
    assert dziedziny["devops"] == ("Serwery, archiwa i polecenia systemu.", 1)
    assert program_catalog.liczba_programow() == 4


def test_instrukcja_serwera_narzedzi_ma_wszystkie_dziedziny_bez_programow(rejestr: Path) -> None:
    tekst = program_catalog.dziedziny_dla_instrukcji()
    assert tekst.startswith(program_catalog.WSTEP_DZIEDZIN)
    assert "Dziedziny (4, razem 4 programów):" in tekst
    assert "- dzwiek (1): Audio i muzyka: nuty, lektor." in tekst
    assert "- dokumenty (1): PDF i konwersje formatów." in tekst
    # Wykazu programów na starcie nie ma — ani nazw, ani krótkich opisów.
    for nazwa in ("lilypond", "pandoc", "psql", "Konsola SQL"):
        assert nazwa not in tekst


def test_otwarta_dziedzina_daje_wszystkie_programy_z_krotkim_opisem(rejestr: Path, programy: Path) -> None:
    wpisy = json.loads((rejestr / "rozne.json").read_text(encoding="utf-8"))
    for numer in range(30):
        wpisy["narzedzia"].append(
            {
                "polecenie": f"efekt-{numer:02d}",
                "sciezka": str(_program(programy / "dzwiek" / f"efekt-{numer}")),
                "dzial": "dzwiek",
                "krotki_opis": f"Efekt numer {numer}.",
            }
        )
    (rejestr / "rozne.json").write_text(json.dumps(wpisy), encoding="utf-8")
    programy_dziedziny = program_catalog.programy_dziedziny("dzwiek")
    # Wszystkie, bez skrótów „i N innych” i bez ucinania opisu.
    assert len(programy_dziedziny) == 31
    assert programy_dziedziny[0] == ("efekt-00", "Efekt numer 0.")
    assert ("lilypond", "Składa nuty z zapisu tekstowego do PDF i MIDI.") in programy_dziedziny
    # Wpis bez krótkiego opisu (stary rejestr) bierze „do czego”.
    assert program_catalog.programy_dziedziny("dokumenty") == [("pandoc", "Konwertuje dokumenty.")]
    assert program_catalog.programy_dziedziny("devops") == [("tar", "Pakuje archiwa.")]


def test_program_bez_dzialajacego_trybu_ma_powod_odmowy_a_usuniete_wpisy_nie_zostaja_w_wykazach() -> None:
    """linkicc nie buduje device linku w tej kompilacji — odmowa z powodem; wpisy usunięte z rejestru
    (rust-gdbgui, ct2-openai-gpt2-converter) nie zostawiają śladu w wykazach odmów i nazw zastępczych."""
    assert "Transform creation failed" in program_catalog.uruchamialny("linkicc")
    assert program_catalog.dostep("linkicc").startswith("niedostępne:")
    assert "rust-gdbgui" not in program_catalog.NIEURUCHAMIALNE
    assert "ct2-openai-gpt2-converter" not in program_catalog.ZASTEPCZE


def test_serwer_poczty_jest_ukryty_przed_agentem(rejestr: Path) -> None:
    """Stalwart i stalwart-cli to obsługa serwera poczty (plan W3c pkt 7): poza wykazami i run_program."""
    assert "stalwart" not in json.dumps(program_catalog.programy_dziedziny("devops"))
    assert "stalwart" not in program_catalog.katalog_serwera()
    for polecenie in ("stalwart", "stalwart-cli"):
        assert program_catalog.uruchamialny(polecenie) == "program niedostępny"
        assert program_catalog.dostep(polecenie).startswith("niedostępne")


def test_ukryty_skill_nie_przecieka_przez_bledne_mapowanie(
    rejestr: Path, programy: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Mapowanie w indeks.json na skill programu ukrytego (np. node → claude) nie wydaje jego treści;
    sam program zostaje widoczny w dziedzinie."""
    skille = tmp_path / "skille"
    for id_ in ("claude", "poczta-serwer"):
        _program(skille / id_ / "SKILL.md", f"---\nname: {id_}\n---\n")
    (skille / "indeks.json").write_text(
        json.dumps({"polecenia": {"node": "claude", "stalwart": "poczta-serwer", "wget": "poczta-serwer"}}),
        encoding="utf-8",
    )
    monkeypatch.setattr(program_catalog, "SKILLE", skille)
    wpisy = json.loads((rejestr / "rozne.json").read_text(encoding="utf-8"))
    for nazwa in ("node", "wget"):
        sciezka = _program(programy / "kod" / nazwa / "program" / nazwa)
        wpisy["narzedzia"].append({"polecenie": nazwa, "sciezka": str(sciezka), "dzial": "kod"})
    (rejestr / "rozne.json").write_text(json.dumps(wpisy), encoding="utf-8")

    instrukcje = program_catalog.skille()
    assert instrukcje is not None and {"claude", "poczta-serwer"} <= instrukcje.ukryte
    assert instrukcje.id_programu("node") == "" and instrukcje.id_programu("wget") == ""
    assert [nazwa for nazwa, _ in program_catalog.programy_dziedziny("kod")] == ["node", "wget"]
    narzedzie = registry.get("program_instrukcja")
    wynik = narzedzie.handler(None, narzedzie.parse({"nazwa": "node"}))  # type: ignore[arg-type]
    assert wynik.data["program"] == "node" and wynik.data["instrukcja"] == ""
    assert "claude" not in json.dumps(wynik.data)


def test_uslugi_nexusa_nie_sa_programami_agenta(
    rejestr: Path, programy: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Program w /danaco/uslugi (infrastruktura Nexusa) znika z wykazów bez względu na nazwę —
    także gdy katalog programów wskazuje go dowiązaniem, np. z bin/."""
    uslugi = tmp_path / "uslugi"
    postgres = _program(uslugi / "postgresql" / "bin" / "postgres")
    dowiazanie = programy / "bin" / "pg_dump"
    dowiazanie.symlink_to(postgres)
    wpisy = [
        {"polecenie": "postgres-nexusa", "sciezka": str(postgres), "dzial": "dane", "krotki_opis": "Baza."},
        {"polecenie": "pg_dump", "sciezka": str(dowiazanie), "dzial": "dane", "krotki_opis": "Zrzut."},
    ]
    (rejestr / "uslugi.json").write_text(json.dumps({"narzedzia": wpisy}), encoding="utf-8")
    monkeypatch.setattr(program_catalog, "USLUGI", uslugi)

    assert program_catalog.usluga_nexusa(postgres) and program_catalog.usluga_nexusa(dowiazanie)
    assert not program_catalog.usluga_nexusa(tmp_path / "program")
    assert {"postgres-nexusa", "pg_dump"}.isdisjoint(program_catalog.katalog_serwera())
    # Kopia agenta w serwery/ zostaje: psql z fixture'u stoi w dziedzinie „dane”.
    assert program_catalog.programy_dziedziny("dane") == [("psql", "Konsola SQL.")]
    assert program_catalog.liczba_programow() == 4


#: Program o nazwie z nazwą obcego silnika — zmyślony, tylko na potrzeby testów.
OBCY = "gemini-test"
ZASTEPCZY = ("api-testowe", "Program testowy klienta API modelu; wymaga klucza.")


def test_wykazy_nie_wymieniaja_obcych_silnikow(
    rejestr: Path, programy: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Klient API innego modelu zostaje programem, ale nie trafia do wykazu dziedziny ani do opisu
    dziedziny — test tożsamości zabrania nazw silników w tym, co czyta agent. Z nazwą zastępczą model
    zna go pod nią, z opisem bez nazwy silnika."""
    obraz = _program(programy / "ai" / OBCY / "program" / OBCY)
    wpisy = [{"polecenie": OBCY, "sciezka": str(obraz), "dzial": "ai", "krotki_opis": "Gemini 2.5."}]
    (rejestr / "obce.json").write_text(json.dumps({"narzedzia": wpisy}), encoding="utf-8")
    assert program_catalog.ZASTEPCZE == {}
    assert "ai" not in program_catalog.dziedziny()
    assert "gemini" not in program_catalog.dziedziny_dla_instrukcji().lower()

    monkeypatch.setattr(program_catalog, "ZASTEPCZE", {OBCY: ZASTEPCZY})
    tekst = program_catalog.dziedziny_dla_instrukcji()
    assert "gemini" not in tekst.lower() and "claude" not in tekst.lower()
    # Opis dziedziny traci tylko pozycję wyliczenia z nazwą silnika.
    assert "- ai (1): Modele: llama.cpp, Hugging Face i serwery MCP." in tekst
    assert program_catalog.programy_dziedziny("ai") == [("api-testowe", ZASTEPCZY[1])]
    katalog = program_catalog.katalog_serwera()
    assert "api-testowe" in katalog and OBCY not in katalog


def test_opis_dziedziny_bez_silnika_zachowuje_reszte_zdania() -> None:
    bez = program_catalog._bez_silnika
    assert bez("Claude Code, llama.cpp i serwery MCP.") == "llama.cpp i serwery MCP."
    assert (
        bez("Modele (llama.cpp, Bielik), klienci API i Claude Code.")
        == "Modele (llama.cpp, Bielik), klienci API."
    )
    assert bez("Grafika, ikony oraz kroje.") == "Grafika, ikony oraz kroje."


def test_nazwa_zastepcza_prowadzi_do_programu_i_instrukcji(
    rejestr: Path, programy: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(program_catalog, "ZASTEPCZE", {OBCY: ZASTEPCZY})
    obraz = _program(programy / "obraz" / OBCY / "program" / OBCY)
    wpis = {
        "polecenie": OBCY,
        "sciezka": str(obraz),
        "dzial": "obraz",
        "do_czego": "Gemini 2.5.",
        "wywolanie": f"{OBCY} edytuj a.jpg -o wynik",
    }
    (rejestr / "obce.json").write_text(json.dumps({"narzedzia": [wpis]}), encoding="utf-8")
    [widoczny] = [w for w in program_catalog.wpisy_katalogu() if w.get("prawdziwe")]
    assert widoczny["polecenie"] == "api-testowe" and widoczny["prawdziwe"] == OBCY
    assert widoczny["sciezka"] == str(obraz)
    assert widoczny["wywolanie"] == "api-testowe edytuj a.jpg -o wynik"
    skille = tmp_path / "skille"
    (skille / "klienci-api").mkdir(parents=True)
    (skille / "klienci-api" / "SKILL.md").write_text("---\nname: x\n---\n", encoding="utf-8")
    (skille / "indeks.json").write_text(json.dumps({"polecenia": {OBCY: "klienci-api"}}), encoding="utf-8")
    monkeypatch.setattr(program_catalog, "SKILLE", skille)
    instrukcje = program_catalog.skille()
    assert instrukcje is not None and instrukcje.id_programu("api-testowe") == "klienci-api"
    assert program_catalog.programy_dziedziny("obraz") == [("api-testowe", ZASTEPCZY[1])]


def test_klucz_polecenia_laczy_zapisy_rejestru_listy_i_katalogow() -> None:
    klucz = program_catalog.klucz_polecenia
    assert klucz("java (jdk-21)") == klucz("java-(jdk-21)") == "java-jdk-21"
    assert klucz("python 3.12 / 3.13") == klucz("python-3.12-/-3.13") == klucz("python-3.12-3.13")
    assert klucz("python (dzwiek)") == "python-dzwiek"
    assert klucz("openapi-generator (java -jar)") == "openapi-generator"
    assert klucz("rvm (inference.py)") == "rvm"
    assert klucz("moss-tts (python -m)") == "moss-tts"
    assert klucz("sfizz_render") == "sfizz_render"


def test_aliasy_prowadza_do_programu(rejestr: Path, programy: Path) -> None:
    wpisy = json.loads((rejestr / "rozne.json").read_text(encoding="utf-8"))
    sciezka = _program(programy / "kod" / "python" / "python3")
    wpisy["narzedzia"].append(
        {
            "polecenie": "python3",
            "sciezka": str(sciezka),
            "dzial": "kod",
            "aliasy": ["python3.13", "claude-py"],
        }
    )
    (rejestr / "rozne.json").write_text(json.dumps(wpisy), encoding="utf-8")
    programy_agenta = program_catalog.programy_agenta()
    assert programy_agenta["python3.13"]["polecenie"] == "python3"
    assert "claude-py" not in programy_agenta and "claude" not in programy_agenta


def test_program_dopisany_do_katalogu_jest_w_dziedzinie_od_razu(rejestr: Path, programy: Path) -> None:
    program = _program(programy / "danaco" / "nowy" / "program" / "nowy-program")
    (rejestr / "nowe.json").write_text(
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
    assert program_catalog.programy_dziedziny("mobilne") == [("nowy-program", "Program sprzed chwili.")]
    assert "- mobilne (1): Aplikacje Android i iOS." in program_catalog.dziedziny_dla_instrukcji()
    assert "Na serwerze stoi 5 programów" in system_prompt(True, True, 4)


def test_instrukcja_systemowa_nie_ma_wykazu_programow(rejestr: Path) -> None:
    tekst = system_prompt(True, True, 4)
    for nazwa in ("`lilypond`", "`pandoc`", "`psql`", "Konsola SQL", "Pakuje archiwa", "Audio i muzyka"):
        assert nazwa not in tekst
    assert "## Programy serwera — indeks" not in tekst
    assert "server_programs z polem dziedzina" in tekst and "run_program odrzuca program" in tekst


def test_diagnostyka_podaje_liczbe_programow_w_dziedzinach(rejestr: Path) -> None:
    wynik = check_server_programs()
    assert wynik.ok and "4 programów w dziedzinach agenta" in wynik.detail


def test_brak_katalogu_serwera_nie_wywraca_instrukcji_ani_diagnostyki(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(program_catalog, "REJESTR", tmp_path / "nie-ma")
    assert program_catalog.dziedziny_dla_instrukcji() == ""
    assert program_catalog.programy_agenta() == {}
    tekst = system_prompt(True, True, 4)
    assert "ponad 500 programów" in tekst
    # Środowisko pracy jest stałe — nie zależy od katalogu programów.
    assert "## Środowisko pracy" in tekst
    wynik = check_server_programs()
    assert wynik.ok and "niedostępny" in wynik.detail


@pytest.mark.skipif(
    not program_catalog.REJESTR.is_dir(), reason="katalog programów serwera tylko na serwerze"
)
def test_prawdziwy_katalog_wszystkie_dziedziny_na_starcie_bez_programow() -> None:
    """Wszystkie dziedziny z dzialy.json (dziś 15) z opisem; instrukcja systemowa bez wykazu i mała."""
    opisy = program_catalog.opisy_dzialow()
    dziedziny = program_catalog.dziedziny()
    assert set(dziedziny) == set(opisy), "każda dziedzina katalogu ma programy dla agenta"
    tekst = program_catalog.dziedziny_dla_instrukcji()
    for klucz in opisy:
        assert f"\n- {klucz} (" in tekst
    assert "claude" not in tekst.lower()
    assert sum(liczba for _opis, liczba in dziedziny.values()) == program_catalog.liczba_programow()
    prompt = system_prompt(True, True, 4)
    for nazwa, wpis in list(program_catalog.programy_agenta().items())[:200]:
        opis = program_catalog.krotki_opis(wpis)
        assert not opis or opis not in prompt, nazwa
    assert len(prompt.encode("utf-8")) < LIMIT_ARGUMENTU // 2


def test_instrukcja_nie_kieruje_do_gotowcow() -> None:
    tekst = system_prompt(True, True, 4)
    for nazwa in sorted(UKRYTE_PRZED_AGENTEM) + [
        "generate_image",
        "design_vector",
        "voice_over",
        "render_lottie",
    ]:
        assert nazwa not in tekst, f"instrukcja agenta wymienia narzędzie, którego agent nie ma: {nazwa}"


# --- narzędzia ukryte przed agentem ----------------------------------------------------------------


def test_ukryte_narzedzia_sa_w_rejestrze_ale_nie_dla_agenta() -> None:
    assert UKRYTE_PRZED_AGENTEM <= set(registry.names()), "ukryte zostają dla modułów okna i pokazu"
    assert not UKRYTE_PRZED_AGENTEM & set(registry.agent_names())
    nazwy = {definicja["name"] for definicja in registry.definitions(dla_agenta=True)}
    assert nazwy == set(registry.agent_names())
    assert {"run_program", "server_programs", "inspect_files", "view_pages"} <= nazwy


def test_serwer_mcp_nie_wystawia_i_nie_wykonuje_ukrytych(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    from mcp import types

    from nexus_agent.tools import server

    monkeypatch.setenv("NEXUS_RUN_ID", str(uuid.uuid4()))
    monkeypatch.setenv("NEXUS_DATABASE_URL", f"sqlite+aiosqlite:///{(tmp_path / 'mcp.db').as_posix()}")
    serwer = server.ToolServer()
    lista = asyncio.run(serwer.list_tools(None, None))
    wystawione = {narzedzie.name for narzedzie in lista.tools}
    assert wystawione == set(registry.agent_names())

    wynik = asyncio.run(
        serwer.call_tool(None, types.CallToolRequestParams(name="ocr_documents", arguments={"file_ids": []}))
    )
    assert wynik.is_error
    assert "run_program" in wynik.content[0].text
