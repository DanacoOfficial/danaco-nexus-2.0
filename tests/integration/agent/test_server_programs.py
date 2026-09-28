"""Programy serwera w instrukcji agenta i narzędzia ukryte przed agentem.

Właściciel ustalił 28 września 2026, że agent nie dostaje gotowców robiących pracę za model:
ma w instrukcji pełny wykaz programów serwera z opisem i sam z nich korzysta przez run_program.
Testy pilnują, że wykaz powstaje z katalogu serwera (także z programu dopisanego przed chwilą),
że nie obiecuje programów, których run_program nie uruchomi, że instrukcja mieści się w limicie
argumentu polecenia i że narzędzia ukryte przed agentem naprawdę do niego nie docierają.
"""

from __future__ import annotations

import asyncio
import json
import uuid
from pathlib import Path

import pytest

from nexus import programy_serwera
from nexus.agent.prompt import system_prompt
from nexus.doctor import check_programy_serwera
from nexus.tools import UKRYTE_PRZED_AGENTEM, registry

#: Limit jednego argumentu polecenia w Linuksie (MAX_ARG_STRLEN) — instrukcja idzie w ``--system-prompt``.
LIMIT_ARGUMENTU = 128 * 1024


@pytest.fixture
def rejestr(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    katalog = tmp_path / "rejestr"
    katalog.mkdir()
    program = tmp_path / "program"
    program.write_text("#!/bin/sh\n", encoding="utf-8")
    wpisy = [
        {
            "polecenie": "lilypond",
            "sciezka": str(program),
            "kategoria": "grafika",
            "do_czego": "Skład nut do PDF z zapisu tekstowego.",
            "wywolanie": "lilypond -o nuty nuty.ly",
        },
        {
            "polecenie": "pandoc",
            "sciezka": str(program),
            "kategoria": "tresci",
            "do_czego": "Konwertuje dokumenty.",
        },
        {
            "polecenie": "systemctl",
            "sciezka": str(program),
            "kategoria": "devops",
            "do_czego": "Usługi systemd.",
        },
        {"polecenie": "claude", "sciezka": str(program), "kategoria": "inne", "do_czego": "Silnik agenta."},
        {"polecenie": "stalwart", "sciezka": str(program), "kategoria": "devops", "do_czego": "Poczta."},
        {
            "polecenie": "stalwart-cli",
            "sciezka": str(program),
            "kategoria": "devops",
            "do_czego": "Konfiguracja serwera poczty.",
        },
        {
            "polecenie": "usuniety",
            "sciezka": str(tmp_path / "nie-ma"),
            "kategoria": "grafika",
            "do_czego": "x",
        },
    ]
    (katalog / "media.json").write_text(json.dumps({"dzial": "media", "narzedzia": wpisy}), encoding="utf-8")
    monkeypatch.setattr(programy_serwera, "REJESTR", katalog)
    return katalog


def test_wykaz_ma_dzial_opis_i_przyklad_wywolania(rejestr: Path) -> None:
    wykaz = programy_serwera.wykaz_dla_instrukcji()
    assert "### Grafika, dźwięk, wideo, 3D" in wykaz
    assert "- `lilypond` — Skład nut do PDF z zapisu tekstowego. Np. `lilypond -o nuty nuty.ly`" in wykaz
    assert "- `pandoc` — Konwertuje dokumenty." in wykaz


def test_wykaz_nie_obiecuje_tego_czego_run_program_nie_uruchomi(rejestr: Path) -> None:
    wykaz = programy_serwera.wykaz_dla_instrukcji()
    # Obsługa serwera, silnik agenta i wpis bez programu na dysku nie trafiają do wykazu.
    assert "systemctl" not in wykaz and "`claude`" not in wykaz and "usuniety" not in wykaz
    assert programy_serwera.liczba_programow() == 2


def test_serwer_poczty_jest_ukryty_przed_agentem(rejestr: Path) -> None:
    """Stalwart i stalwart-cli to obsługa serwera poczty (plan W3c pkt 7): poza wykazem i run_program."""
    wykaz = programy_serwera.wykaz_dla_instrukcji()
    assert "stalwart" not in wykaz
    assert "stalwart" not in programy_serwera.katalog_serwera()
    for polecenie in ("stalwart", "stalwart-cli"):
        assert programy_serwera.uruchamialny(polecenie) == "program niedostępny"
        assert programy_serwera.dostep(polecenie).startswith("niedostępne")


def test_uslugi_nexusa_nie_sa_programami_agenta(
    rejestr: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Program w /danaco/uslugi (infrastruktura Nexusa) znika z wykazu bez względu na nazwę —
    także gdy katalog programów wskazuje go dowiązaniem, np. z bin/."""
    uslugi = tmp_path / "uslugi"
    (uslugi / "postgresql" / "bin").mkdir(parents=True)
    postgres = uslugi / "postgresql" / "bin" / "postgres"
    postgres.write_text("#!/bin/sh\n", encoding="utf-8")
    postgres.chmod(0o755)
    dowiazanie = tmp_path / "bin-pg_dump"
    dowiazanie.symlink_to(postgres)
    wpisy = [
        {"polecenie": "postgres-nexusa", "sciezka": str(postgres), "kategoria": "dane", "do_czego": "Baza."},
        {"polecenie": "pg_dump", "sciezka": str(dowiazanie), "kategoria": "dane", "do_czego": "Zrzut."},
    ]
    (rejestr / "uslugi.json").write_text(json.dumps({"narzedzia": wpisy}), encoding="utf-8")
    monkeypatch.setattr(programy_serwera, "USLUGI", uslugi)

    assert programy_serwera.usluga_nexusa(postgres) and programy_serwera.usluga_nexusa(dowiazanie)
    assert not programy_serwera.usluga_nexusa(tmp_path / "program")
    assert {"postgres-nexusa", "pg_dump"}.isdisjoint(programy_serwera.katalog_serwera())
    wykaz = programy_serwera.wykaz_dla_instrukcji()
    assert "postgres-nexusa" not in wykaz and "pg_dump" not in wykaz
    assert programy_serwera.liczba_programow() == 2


def test_program_dopisany_do_katalogu_jest_w_instrukcji_od_razu(rejestr: Path, tmp_path: Path) -> None:
    program = tmp_path / "nowy"
    program.write_text("#!/bin/sh\n", encoding="utf-8")
    (rejestr / "nowe.json").write_text(
        json.dumps(
            {
                "narzedzia": [
                    {
                        "polecenie": "nowy-program",
                        "sciezka": str(program),
                        "kategoria": "dane",
                        "do_czego": "Program sprzed chwili.",
                    }
                ]
            }
        ),
        encoding="utf-8",
    )
    tekst = system_prompt(True, True, 4)
    assert "`nowy-program` — Program sprzed chwili." in tekst
    assert "Na serwerze stoi 3 programów" in tekst


def test_diagnostyka_podaje_liczbe_programow_w_instrukcji(rejestr: Path) -> None:
    wynik = check_programy_serwera()
    assert wynik.ok and "2 programów w wykazie instrukcji agenta" in wynik.detail


def test_brak_katalogu_serwera_nie_wywraca_instrukcji_ani_diagnostyki(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(programy_serwera, "REJESTR", tmp_path / "nie-ma")
    assert programy_serwera.wykaz_dla_instrukcji() == ""
    assert "ponad 500 programów" in system_prompt(True, True, 4)
    wynik = check_programy_serwera()
    assert wynik.ok and "niedostępny" in wynik.detail


@pytest.mark.skipif(
    not programy_serwera.REJESTR.is_dir(), reason="katalog programów serwera tylko na serwerze"
)
def test_instrukcja_z_prawdziwym_katalogiem_miesci_sie_w_argumencie() -> None:
    tekst = system_prompt(True, True, 4)
    assert "## Wykaz programów serwera" in tekst
    # Zapas na wzrost katalogu: przy 128 KiB polecenie CLI nie wystartowałoby wcale (E2BIG).
    assert len(tekst.encode("utf-8")) < LIMIT_ARGUMENTU - 16 * 1024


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

    from nexus import mcp_server

    monkeypatch.setenv("NEXUS_RUN_ID", str(uuid.uuid4()))
    monkeypatch.setenv("NEXUS_DATABASE_URL", f"sqlite+aiosqlite:///{(tmp_path / 'mcp.db').as_posix()}")
    serwer = mcp_server.ToolServer()
    lista = asyncio.run(serwer.list_tools(None, None))
    wystawione = {narzedzie.name for narzedzie in lista.tools}
    assert wystawione == set(registry.agent_names())

    wynik = asyncio.run(
        serwer.call_tool(None, types.CallToolRequestParams(name="ocr_documents", arguments={"file_ids": []}))
    )
    assert wynik.is_error
    assert "run_program" in wynik.content[0].text
