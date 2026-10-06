"""Kilka kont Claude w profilu CLI: wybór, przerwy po limicie i przejście przebiegu na inne konto."""

from __future__ import annotations

import os
import subprocess
import sys
import time
from collections.abc import Iterator
from pathlib import Path

import pytest
from sqlalchemy import select
from support.run_setup import calls, events, prepare

from nexus_agent.diagnostics import check as diagnostics_check
from nexus_agent.diagnostics import claude as claude_checks
from nexus_agent.engine import accounts
from nexus_agent.engine.runner import PROMPT_ZMIANY_KONTA, AgentRunner, cli_environment, read_oauth_token
from nexus_agent.db import Message, Run

TOKENY = {f"konto-{n}": f"sk-ant-oat01-{str(n) * 70}" for n in (1, 2, 3)}
ZAPISZ_TOKEN = Path(__file__).resolve().parents[2] / "deploy" / "zapisz-token.sh"


@pytest.fixture(autouse=True)
def bez_przerw() -> Iterator[None]:
    accounts.wyczysc_przerwy()
    yield
    accounts.wyczysc_przerwy()


def zapisz_konta(profil: Path, nazwy: tuple[str, ...] = ("konto-1", "konto-2", "konto-3")) -> None:
    katalog = profil / accounts.KATALOG_KONT
    katalog.mkdir(parents=True, exist_ok=True)
    for nazwa in nazwy:
        (katalog / nazwa).write_text(TOKENY[nazwa] + "\n", encoding="utf-8")


# --- wybór kont ---------------------------------------------------------------------------


def test_konta_w_kolejnosci_nazw_bez_pustych_i_ukrytych(tmp_path: Path) -> None:
    katalog = tmp_path / accounts.KATALOG_KONT
    katalog.mkdir()
    for nazwa, tresc in (("konto-10", "c"), ("konto-2", "b\n"), ("konto-1", " a \n"), ("puste", "")):
        (katalog / nazwa).write_text(tresc, encoding="utf-8")
    (katalog / ".konto-3.nowy").write_text("x", encoding="utf-8")
    (tmp_path / accounts.PLIK_TOKENU).write_text("stary", encoding="utf-8")
    assert [(k.nazwa, k.token) for k in accounts.konta(tmp_path)] == [
        ("konto-1", "a"),
        ("konto-2", "b"),
        ("konto-10", "c"),
    ]


def test_bez_katalogu_kont_zostaje_stary_token(tmp_path: Path) -> None:
    assert accounts.konta(tmp_path) == []
    assert read_oauth_token(tmp_path) == ""
    (tmp_path / accounts.PLIK_TOKENU).write_text("stary\n", encoding="utf-8")
    assert accounts.konta(tmp_path) == [accounts.Konto(accounts.PLIK_TOKENU, "stary")]
    assert read_oauth_token(tmp_path) == "stary"


def test_przerwa_przesuwa_wybor_na_nastepne_konto(tmp_path: Path) -> None:
    zapisz_konta(tmp_path)
    assert accounts.wybierz(tmp_path).nazwa == "konto-1"
    accounts.odsun(tmp_path, "konto-1", accounts.LIMIT)
    assert accounts.wybierz(tmp_path).nazwa == "konto-2"
    assert read_oauth_token(tmp_path) == TOKENY["konto-2"]
    assert accounts.wybierz(tmp_path, pomin={"konto-2"}).nazwa == "konto-3"
    assert accounts.wybierz(tmp_path, pomin={"konto-1", "konto-2", "konto-3"}) is None


def test_gdy_odpoczywaja_wszystkie_wraca_najwczesniejsze(tmp_path: Path) -> None:
    zapisz_konta(tmp_path)
    teraz = time.time()
    accounts.odsun(tmp_path, "konto-1", accounts.LOGOWANIE)
    accounts.odsun(tmp_path, "konto-2", accounts.LIMIT, do_chwili=teraz + 600)
    accounts.odsun(tmp_path, "konto-3", accounts.LIMIT, do_chwili=teraz + 60)
    assert accounts.wybierz(tmp_path).nazwa == "konto-3"
    # Chwila odnowienia spoza rozsądnego zakresu nie wydłuża przerwy ponad domyślną.
    koniec = accounts.odsun(tmp_path, "konto-3", accounts.LIMIT, do_chwili=teraz + 10**9)
    assert koniec <= time.time() + accounts.PRZERWA_LIMIT_S


def test_rodzaj_bledu() -> None:
    assert accounts.rodzaj_bledu("You've hit your session limit · resets 7:50pm (UTC)") == accounts.LIMIT
    assert accounts.rodzaj_bledu("Failed to authenticate. API Error: 401") == accounts.LOGOWANIE
    assert accounts.rodzaj_bledu("TypeError: nieoczekiwany błąd") is None


def test_srodowisko_cli_z_tokenem_wskazanego_konta(tmp_path: Path) -> None:
    from nexus_agent.config import Settings

    zapisz_konta(tmp_path / "profil")
    settings = Settings(data_dir=tmp_path / "dane", claude_profile_dir=tmp_path / "profil")
    assert cli_environment(settings, tmp_path)["CLAUDE_CODE_OAUTH_TOKEN"] == TOKENY["konto-1"]
    drugie = accounts.Konto("konto-2", TOKENY["konto-2"])
    assert cli_environment(settings, tmp_path, konto=drugie)["CLAUDE_CODE_OAUTH_TOKEN"] == TOKENY["konto-2"]


# --- przebieg agenta ----------------------------------------------------------------------


async def test_przebieg_po_limicie_przechodzi_na_kolejne_konto(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    settings, database, conversation_id, run_id, _file_id, log = await prepare(tmp_path, monkeypatch, "limit")
    zapisz_konta(settings.claude_profile_dir)
    monkeypatch.setenv("FAKE_CLAUDE_LIMIT_TOKENY", TOKENY["konto-1"])
    await AgentRunner(settings, database).execute(run_id)

    async with database.session() as session:
        run = await session.get(Run, run_id)
        odpowiedzi = (
            await session.scalars(
                select(Message).where(Message.run_id == run_id, Message.role == "assistant")
            )
        ).all()
    assert run is not None and run.status == "done", run.error if run else None
    wywolania = calls(log)
    assert [w["token"] for w in wywolania] == [TOKENY["konto-1"], TOKENY["konto-2"]]
    # Druga próba wznawia sesję pierwszej i dostaje polecenie jeszcze raz.
    sesja = wywolania[0]["args"][wywolania[0]["args"].index("--session-id") + 1]
    assert wywolania[1]["args"][wywolania[1]["args"].index("--resume") + 1] == sesja
    assert wywolania[1]["prompt"].startswith(PROMPT_ZMIANY_KONTA)
    assert wywolania[1]["prompt"].endswith(wywolania[0]["prompt"])
    # Komunikat CLI o limicie nie trafia do rozmowy.
    teksty = " ".join(str(m.content) for m in odpowiedzi)
    assert "limit" not in teksty and "Gotowe" in teksty
    assert (await events(database, run_id))[-1].type == "run.completed"

    # Konto z limitem odpoczywa: następne zadanie zaczyna od razu na drugim.
    from support.run_setup import add_run

    drugi = await add_run(database, conversation_id, "Jeszcze raz")
    await AgentRunner(settings, database).execute(drugi)
    assert calls(log)[-1]["token"] == TOKENY["konto-2"]
    assert len(calls(log)) == 3


async def test_blad_logowania_tez_zmienia_konto(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    settings, database, _conversation_id, run_id, _file_id, log = await prepare(
        tmp_path, monkeypatch, "limit"
    )
    zapisz_konta(settings.claude_profile_dir)
    monkeypatch.setenv("FAKE_CLAUDE_ZLE_TOKENY", TOKENY["konto-1"])
    monkeypatch.setenv("FAKE_CLAUDE_LIMIT_TOKENY", TOKENY["konto-2"])
    await AgentRunner(settings, database).execute(run_id)
    async with database.session() as session:
        run = await session.get(Run, run_id)
    assert run is not None and run.status == "done"
    assert [w["token"] for w in calls(log)] == [TOKENY[n] for n in ("konto-1", "konto-2", "konto-3")]


async def test_gdy_wszystkie_konta_wyczerpane_przebieg_konczy_sie_bledem(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    settings, database, _conversation_id, run_id, _file_id, log = await prepare(
        tmp_path, monkeypatch, "limit"
    )
    zapisz_konta(settings.claude_profile_dir)
    monkeypatch.setenv("FAKE_CLAUDE_LIMIT_TOKENY", ",".join(TOKENY.values()))
    await AgentRunner(settings, database).execute(run_id)
    async with database.session() as session:
        run = await session.get(Run, run_id)
    assert run is not None and run.status == "failed"
    # Użytkownik nie dowiaduje się o kontach silnika ani ich limitach.
    assert "przeciążona" in run.error and "limit" not in run.error
    assert len(calls(log)) == 3


async def test_jedno_konto_bez_katalogu_nie_ponawia(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    settings, database, _conversation_id, run_id, _file_id, log = await prepare(
        tmp_path, monkeypatch, "limit"
    )
    monkeypatch.setenv("FAKE_CLAUDE_LIMIT_TOKENY", "token-testowy")
    await AgentRunner(settings, database).execute(run_id)
    async with database.session() as session:
        run = await session.get(Run, run_id)
    assert run is not None and run.status == "failed"
    assert [w["token"] for w in calls(log)] == ["token-testowy"]


# --- doctor ---------------------------------------------------------------------------------


def test_doctor_sprawdza_kazde_konto(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    from nexus_agent.config import Settings

    zapisz_konta(tmp_path / "profil")
    (tmp_path / "profil" / accounts.KATALOG_KONT / "konto-4").write_text("zly-token", encoding="utf-8")
    settings = Settings(
        data_dir=tmp_path / "dane", claude_profile_dir=tmp_path / "profil", claude_bin=sys.executable
    )

    def udawany_run(polecenie: list[str], timeout: float, env: dict[str, str] | None = None, **_: object):
        token = (env or {}).get("CLAUDE_CODE_OAUTH_TOKEN", "")
        if token == TOKENY["konto-2"]:
            wyjscie = '{"is_error": true, "result": "You\'ve hit your session limit"}'
        elif token == "zly-token":
            wyjscie = '{"is_error": true, "result": "Failed to authenticate"}'
        else:
            wyjscie = '{"is_error": false, "result": "OK"}'
        return subprocess.CompletedProcess(polecenie, 0, wyjscie, "")

    monkeypatch.setattr(diagnostics_check, "run_program", udawany_run)
    tokeny = {c.name: c.ok for c in claude_checks.check_claude_cli(settings)}
    assert tokeny == {
        "claude cli": True,
        "token konto-1": True,
        "token konto-2": True,
        "token konto-3": True,
        "token konto-4": False,
    }
    online = {c.name: c for c in claude_checks.check_claude_online(settings)}
    assert [n for n, c in online.items() if c.ok] == ["claude online konto-1", "claude online konto-3"]
    assert "limit" in online["claude online konto-2"].detail
    assert "--konto konto-4" in online["claude online konto-4"].detail


# --- zapisz-token.sh ----------------------------------------------------------------------


@pytest.mark.skipif(sys.platform == "win32", reason="skrypt bash")
@pytest.mark.parametrize("konto", ["konto-2", ""])
def test_zapisz_token_do_konta(tmp_path: Path, konto: str) -> None:
    profil = tmp_path / "profil"
    env = {
        **os.environ,
        "NEXUS_USLUGA_UZYTKOWNIK": subprocess.run(
            ["id", "-un"], capture_output=True, text=True
        ).stdout.strip(),
        "NEXUS_CLAUDE_PROFILE_DIR": str(profil),
    }
    wynik = subprocess.run(
        ["bash", str(ZAPISZ_TOKEN), *(["--konto", konto] if konto else [])],
        input=TOKENY["konto-2"][:40] + "\n" + TOKENY["konto-2"][40:] + "\n\n",
        capture_output=True,
        text=True,
        env=env,
        check=True,
    )
    cel = profil / accounts.KATALOG_KONT / konto if konto else profil / accounts.PLIK_TOKENU
    assert cel.read_text(encoding="utf-8").strip() == TOKENY["konto-2"]
    assert oct(cel.stat().st_mode & 0o777) == "0o600"
    assert TOKENY["konto-2"] not in wynik.stdout + wynik.stderr
    assert sorted(p.name for p in cel.parent.iterdir()) == [cel.name]


def test_zapisz_token_odrzuca_zla_nazwe_konta(tmp_path: Path) -> None:
    env = {
        **os.environ,
        "NEXUS_USLUGA_UZYTKOWNIK": subprocess.run(
            ["id", "-un"], capture_output=True, text=True
        ).stdout.strip(),
        "NEXUS_CLAUDE_PROFILE_DIR": str(tmp_path),
    }
    wynik = subprocess.run(
        ["bash", str(ZAPISZ_TOKEN), "--konto", "../zle"], input="", capture_output=True, text=True, env=env
    )
    assert wynik.returncode == 1 and not any(tmp_path.iterdir())
