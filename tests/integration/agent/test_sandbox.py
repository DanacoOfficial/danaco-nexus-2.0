# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           tests/integration/agent/test_sandbox.py
# Responsibility:   Implements test_sandbox.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl

"""Piaskownica agenta: co proces CLI widzi, a czego nie.

Instrukcja trybu Kod mówiła agentowi „nie wychodź poza katalog projektu”, ale ani Read, ani
Bash tego nie egzekwowały — wystarczyła ścieżka bezwzględna, żeby przeczytać kod Nexusa albo
cudzy projekt na serwerze. Te testy sprawdzają, że ograniczenie robi teraz jądro: w przestrzeni
montowań procesu CLI tamtych katalogów po prostu nie ma.

Bez działającego ``bwrap`` testy są pomijane — poza serwerem to normalne. Na serwerze
koordynator ustawia ``DANACO_NEXUS_2_REQUIRE_SANDBOX=1``: wtedy brak piaskownicy jest błędem
każdego testu, bo pominięcie przeszłoby po cichu tam, gdzie agent kont klientów odmawia pracy.
"""

from __future__ import annotations

import contextlib
import os
import shlex
import socket
import subprocess
from collections.abc import Iterator
from pathlib import Path

import pytest
from nexus_agent.config import Settings
from nexus_agent.engine import runner
from nexus_agent.sandbox import (
    bwrap,
    bwrap_constants,
    bwrap_runtime,
    sandbox_environment,
)
from nexus_agent.sandbox.policy import sandbox_active

from support.sandbox import in_sandbox, required_sandbox, sandbox_mark  # noqa: F401

pytestmark = sandbox_mark


DANACO_NEXUS_2_CODE = Path(runner.__file__).resolve()


def test_user_project_is_visible(tmp_path: Path) -> None:
    (tmp_path / "notatka.txt").write_text("treść użytkownika\n", encoding="utf-8")
    assert "treść użytkownika" in in_sandbox("cat notatka.txt", tmp_path)


def test_nexus_code_is_invisible(tmp_path: Path) -> None:
    assert DANACO_NEXUS_2_CODE.is_file(), "test nie ma sensu bez pliku odniesienia"
    output = in_sandbox(f"cat {DANACO_NEXUS_2_CODE} 2>&1", tmp_path)
    assert "No such file" in output or "Nie ma" in output
    assert "Przebieg agenta" not in output


def test_other_server_projects_are_invisible(tmp_path: Path) -> None:
    """Na dysku stoją inne projekty, kod Nexusa i dane kont; agent jednego konta nie ma wstępu do
    żadnego.

    Korzeń drzewa serwera wyznacza konfiguracja piaskownicy (katalog nad ``TOOLCHAIN``), a nie
    ścieżka zapisana w teście: układ katalogów różni się między serwerami, a test ma sprawdzać
    na każdym, zamiast pomijać się po cichu. Z korzenia widać wyłącznie łańcuch narzędzi i drogę
    do katalogu roboczego. Sama droga musi istnieć, więc jej kolejne człony są w piaskownicy
    widoczne jako puste katalogi. Liczy się to, że nic poza wskazanym katalogiem nie ma
    zawartości — i to sprawdza ten test.
    """
    if not bwrap_constants.TOOLCHAIN.is_dir():
        pytest.skip("brak łańcucha narzędzi serwera")
    root = bwrap_constants.TOOLCHAIN.parent
    visible = set(in_sandbox(f"ls -A {root} 2>&1", tmp_path).split())
    on_disk = {p.name for p in root.iterdir()} - {bwrap_constants.TOOLCHAIN.name}
    assert bwrap_constants.TOOLCHAIN.name in visible, (
        f"piaskownica nie pokazała korzenia: {visible}"
    )
    assert on_disk, "test nie ma sensu, gdy obok łańcucha narzędzi nic nie leży"
    # Katalog roboczy leży czasem pod korzeniem (bramka z sesji agenta ustawia TMPDIR w .tmp
    # projektu): wtedy jego człony są widoczne, ale tylko jako droga — bez zawartości.
    working = tmp_path.resolve()
    route = working.relative_to(root).parts if working.is_relative_to(root) else ()
    foreign = (visible & on_disk) - set(route[:1])
    assert not foreign, f"agent widzi cudze katalogi serwera: {foreign}"
    for depth in range(1, len(route)):
        level = root.joinpath(*route[:depth])
        inside = in_sandbox(f"ls -A {level} 2>&1", tmp_path).split()
        assert inside == [route[depth]], f"w {level} widać więcej niż drogę: {inside}"


def test_toolchain_stays_available(tmp_path: Path) -> None:
    """Bez programów serwera moduł Kod nie miałby czym budować ani testować."""
    assert "bin" in in_sandbox("ls /danaco-nexus/danaco-programs", tmp_path)


def test_write_outside_given_directory_is_impossible(tmp_path: Path) -> None:
    output = in_sandbox("touch /usr/proba 2>&1; echo koniec", tmp_path)
    assert "koniec" in output
    assert not Path("/usr/proba").exists()


# --- sieć (KR-2) -------------------------------------------------------------------------


#: Usługi serwera na pętli zwrotnej: API Nexusa, Qdrant, serwer chmury.
SERVER_SERVICES = (8930, 6335, 8940)


def _trial(port: int) -> str:
    return (
        f"(exec 3<>/dev/tcp/127.0.0.1/{port}) 2>/dev/null && echo {port}:polaczenie || echo "
        f"{port}:brak"
    )


@contextlib.contextmanager
def _listen() -> Iterator[int]:
    """Własny serwer na pętli zwrotnej hosta — usługi serwera nie muszą akurat działać."""
    with socket.create_server(("127.0.0.1", 0)) as server:
        yield server.getsockname()[1]


def test_server_loopback_is_out_of_reach(tmp_path: Path) -> None:
    """Domyślna piaskownica nie ma sieci hosta: API, Qdrant i chmura są nieosiągalne."""
    with _listen() as port:
        with socket.create_connection(("127.0.0.1", port), timeout=5):
            pass  # z hosta port jest osiągalny — inaczej test niczego by nie dowodził
        ports = (port, *SERVER_SERVICES)
        output = in_sandbox("; ".join(_trial(p) for p in ports), tmp_path)
    assert output.split() == [f"{p}:brak" for p in ports]


def test_no_route_to_server_services_through_proxy_either(tmp_path: Path, monkeypatch) -> None:
    """Łącze pośrednika daje internet, ale pętli zwrotnej serwera nie — nawet na
    dozwolonym porcie."""
    from nexus_agent.sandbox import network_policy, network_proxy

    with _listen() as port:
        monkeypatch.setattr(network_policy, "allowed_ports", lambda: frozenset({80, 443, port}))
        script = (
            f"{_trial(port)}; echo $HTTPS_PROXY; "
            "exec 3<>/dev/tcp/127.0.0.1/3128; "
            f"printf 'CONNECT 127.0.0.1:{port} HTTP/1.1\\r\\n\\r\\n' >&3; head -c 12 <&3; echo"
        )
        with network_proxy.Join() as join:
            args = bwrap.command(
                bwrap_runtime.find_bwrap(),
                ["/usr/bin/bash", "-c", script],
                cwd=tmp_path,
                write=(tmp_path,),
                proxy=join,
            )
            result = subprocess.run(args, capture_output=True, text=True, timeout=60, check=False)
    expected = [f"{port}:brak", "http://127.0.0.1:3128", "HTTP/1.1 403"]
    assert result.stdout.splitlines() == expected, result.stderr


def test_setting_disables_sandbox() -> None:
    assert sandbox_active(Settings(sandbox_enabled=False)) is False


# --- środowisko procesu ------------------------------------------------------------------


def test_server_environment_does_not_enter_sandbox(tmp_path: Path, monkeypatch) -> None:
    """W środowisku procesu roboczego stoi adres bazy i ścieżki do plików z kluczami.

    `bwrap` bez `--clearenv` dziedziczy je w całości, a program uruchomiony w piaskownicy
    (`node -p process.env`, `python -c "import os;print(os.environ)"`) wypisuje je jednym
    poleceniem. Sekretów i tak nie widać — ale adresy, ścieżki i nazwy usług wewnętrznych
    to wyciek, którego nie musi być.
    """
    monkeypatch.setenv("DANACO_NEXUS_2_SECRETS", "sekret-do-wykrycia")
    monkeypatch.setenv("DANACO_NEXUS_2_DATABASE_URL", "postgresql://ktos:haslo@host/baza")
    output = in_sandbox("env", tmp_path)
    assert "sekret-do-wykrycia" not in output
    assert "postgresql://" not in output
    visible = {row.split("=", 1)[0] for row in output.splitlines() if "=" in row}
    assert not {name for name in visible if name.startswith("DANACO_NEXUS_2_")}
    # To, bez czego programy nie ruszą, zostaje.
    assert {"PATH", "HOME"} <= visible


def test_variables_list_builds_environment_from_scratch(monkeypatch) -> None:
    """Wykaz jest dodający, nie odejmujący — nowa zmienna nie przecieka sama z siebie."""
    monkeypatch.setenv("DANACO_NEXUS_2_NEW_VARIABLE", "cokolwiek")
    clean = sandbox_environment.base_environment(home="/tmp/dom")
    assert "DANACO_NEXUS_2_NEW_VARIABLE" not in clean
    assert clean["HOME"] == "/tmp/dom" and clean["TMPDIR"] == "/tmp/dom"
    assert clean["PATH"]


def test_cli_environment_passes_only_cli_settings() -> None:
    """Proces CLI dostaje swoje zmienne; konfiguracja Nexusa zostaje po stronie serwera."""
    from nexus_agent.engine.cli_environment import filter_cli_environment

    clean = filter_cli_environment(
        {
            "CLAUDE_CONFIG_DIR": "/profil",
            "CLAUDE_CODE_OAUTH_TOKEN": "token",
            "MCP_TIMEOUT": "1000",
            "DANACO_NEXUS_2_DATABASE_URL": "postgresql://ktos:haslo@host/baza",
            "DANACO_NEXUS_2_PAYMENTS_STRIPE_KEY_FILE": "/dane/stripe",
            "HOME": "/dom",
        }
    )
    assert clean["CLAUDE_CONFIG_DIR"] == "/profil"
    assert clean["CLAUDE_CODE_OAUTH_TOKEN"] == "token"
    assert clean["MCP_TIMEOUT"] == "1000"
    assert clean["HOME"] == "/dom"
    assert not [name for name in clean if name.startswith("DANACO_NEXUS_2_")]


# --- wgląd w system i konfigurację serwera (W2-16) -----------------------------------------

#: Ścieżki, których z żadnej piaskownicy nie widać: konfiguracja serwera i usług, dane kont,
#: katalogi domowe i dzienniki. ``/danaco/nexus`` poza przestrzenią zadania też nie.
HIDDEN = (
    "/etc/danaco",
    "/etc/caddy/Caddyfile",
    "/etc/systemd/system",
    "/etc/ssh/sshd_config",
    "/etc/sudoers",
    "/etc/shadow",
    "/etc/environment",
    "/etc/ssl/private",
    "/etc/claude-code",
    "/danaco/uslugi",
    "/danaco/nexus",
    "/danaco/poczta",
    "/danaco/uzytkownik",
    "/danaco/kosz",
    "/root",
    "/home",
    "/var/log",
)


#: Jedyny katalog z ``/etc/danaco`` widoczny w piaskownicy: klucze darmowych API (decyzja
#: właściciela). Wchodzi do ``_sprawdz_wglad`` jak katalog zamontowany, więc
#: ``/etc/danaco`` może pokazać wyłącznie ten podkatalog.
API_KEYS = Path("/etc/danaco/klucze")


#: Znacznik zmiennej procesu roboczego — nie może się pojawić nigdzie w piaskownicy.
SERVER_VARIABLE = ("DANACO_NEXUS_2_SERVER_PROBE_VARIABLE", "wartosc-serwera-w216")


VIEW_SCRIPT = (
    "for p in " + " ".join(HIDDEN) + "; do "
    '[ -e "$p" ] && echo "WIDAC $p: $(ls -A "$p" 2>&1 | tr "\\n" " ")"; done; '
    "touch /danaco-nexus/danaco-programs/proba-w216 2>/dev/null && echo ZAPIS-W-PROGRAMACH; "
    "cat /etc/ssl/certs/ca-certificates.crt >/dev/null && echo CERTYFIKATY; "
    "grep -l wartosc-serwera-w21[6] /proc/[0-9]*/environ /proc/[0-9]*/cmdline 2>/dev/null; "
    "echo KONIEC"
)


def _check_view(output: str, *mounted: Path) -> None:
    """Nic z ``NIEWIDOCZNE`` nie istnieje — poza drogą do katalogu zadania, bez zawartości."""
    mounted = (*mounted, API_KEYS)
    assert "KONIEC" in output and "CERTYFIKATY" in output, output
    assert "ZAPIS-W-PROGRAMACH" not in output, "łańcuch narzędzi musi być tylko do odczytu"
    assert not Path("/danaco-nexus/danaco-programs/proba-w216").exists()
    assert "/proc/" not in output, f"środowisko serwera widać w procesie piaskownicy: {output}"
    for row in output.splitlines():
        if not row.startswith("WIDAC "):
            continue
        path, _, contents = row.removeprefix("WIDAC ").partition(": ")
        # Droga do zamontowanego katalogu musi istnieć, ale pokazuje wyłącznie swój kolejny człon.
        route = {
            directory.resolve().relative_to(path).parts[0]
            for directory in mounted
            if directory.resolve().is_relative_to(path) and directory.resolve() != Path(path)
        }
        assert route and set(contents.split()) <= route, f"w piaskownicy widać {path}: {contents}"


def test_only_api_keys_directory_mounted_from_etc_danaco(tmp_path: Path) -> None:
    """Z ``/etc/danaco`` do piaskownicy wchodzi wyłącznie ``klucze`` — tylko do odczytu."""
    from_danaco = [
        entry for entry in bwrap_constants.ALLOWED_ETC_PATHS if entry.split("/")[0] == "danaco"
    ]
    assert from_danaco == ["danaco/klucze"]
    args = bwrap.command(
        bwrap_runtime.find_bwrap(), ["/usr/bin/true"], cwd=tmp_path, write=(tmp_path,)
    )
    etc_danaco = {arg for arg in args if arg == "/etc/danaco" or arg.startswith("/etc/danaco/")}
    if not API_KEYS.is_dir():
        assert not etc_danaco, etc_danaco
        pytest.skip("na tym serwerze nie ma /etc/danaco/klucze")
    assert etc_danaco == {str(API_KEYS)}, etc_danaco
    trojki = [args[i : i + 3] for i in range(len(args) - 2)]
    assert ["--ro-bind", str(API_KEYS), str(API_KEYS)] in trojki
    assert not [t for t in trojki if t[0] == "--bind" and str(API_KEYS) in t[1:]], (
        "klucze tylko do odczytu"
    )
    files = sorted(file.name for file in API_KEYS.iterdir() if file.is_file())
    # Treści kluczy nie wypisujemy — tylko to, czy da się je odczytać.
    output = in_sandbox(
        "ls -A /etc/danaco; echo ---; ls -A /etc/danaco/klucze; echo ---; "
        'for p in /etc/danaco/klucze/*; do cat "$p" >/dev/null && echo CZYTELNY; done; '
        "touch /etc/danaco/klucze/proba 2>/dev/null && echo ZAPIS; echo KONIEC",
        tmp_path,
    )
    danaco, keys, rest = output.split("---\n")
    assert danaco.split() == ["klucze"], output
    assert sorted(keys.split()) == files, output
    assert rest.split().count("CZYTELNY") == len(files), output
    assert "ZAPIS" not in rest and "KONIEC" in rest, output
    assert not (API_KEYS / "proba").exists()


def test_system_not_visible_from_cli_sandbox(tmp_path: Path, monkeypatch) -> None:
    """Proces CLI agenta: ta sama bwrap, którą buduje ``_run_cli``."""
    from nexus_agent.engine.cli_command import cli_directory, cli_in_sandbox
    from nexus_agent.engine.cli_environment import cli_environment

    monkeypatch.setenv(*SERVER_VARIABLE)
    settings = Settings(data_dir=tmp_path / "dane", claude_profile_dir=tmp_path / "profil")
    project, run_dir, socket = tmp_path / "projekt", tmp_path / "run", tmp_path / "gniazda"
    for directory in (settings.claude_profile_dir, project, run_dir, socket):
        directory.mkdir(parents=True)
    command, srodowisko, pipe = cli_in_sandbox(
        settings,
        ["/usr/bin/bash", "-c", VIEW_SCRIPT],
        cli_environment(settings, run_dir, code=True),
        cwd=project,
        run_dir=run_dir,
        socket_directory=socket,
        join=None,
    )
    assert pipe is None, "bez pliku z tokenem nie ma czego przekazywać"
    result = subprocess.run(
        command, env=srodowisko, capture_output=True, text=True, timeout=60, check=False
    )
    # Katalog wersji CLI wchodzi do piaskownicy tylko do odczytu, pod swoją ścieżką: jego droga
    # (/danaco/uslugi/claude/wersje) jest widoczna, ale nic poza nim.
    _check_view(
        result.stdout + result.stderr,
        project,
        run_dir,
        socket,
        settings.claude_profile_dir,
        cli_directory(settings),
    )


def test_only_cli_versions_directory_visible_from_services_in_cli_sandbox(tmp_path: Path) -> None:
    """Z ``/danaco/uslugi`` widać wyłącznie drogę do katalogu wersji CLI, a w nim to, co leży na
    serwerze.

    Rodzeństwo (inna wersja, skrypty aktualizacji, wtyczki, ``bin``) i pozostałe usługi
    (PostgreSQL, Qdrant, Caddy…) nie istnieją; sam katalog wersji jest tylko do odczytu.
    """
    from nexus_agent.engine.cli_command import cli_directory, cli_in_sandbox
    from nexus_agent.engine.cli_environment import cli_environment

    settings = Settings(data_dir=tmp_path / "dane", claude_profile_dir=tmp_path / "profil")
    directory = cli_directory(settings)
    services = Path("/danaco/uslugi")
    if not directory.is_relative_to(services) or not directory.is_dir():
        pytest.skip("CLI nie leży w /danaco/uslugi na tym systemie")
    project, run_dir, socket = tmp_path / "projekt", tmp_path / "run", tmp_path / "gniazda"
    for dir_ in (settings.claude_profile_dir, project, run_dir, socket):
        dir_.mkdir(parents=True)
    route = directory.relative_to(services).parts
    directories = " ".join(str(services.joinpath(*route[:i])) for i in range(1, len(route) + 1))
    script = (
        f'for d in /danaco/uslugi {directories}; do echo "LS $d: $(ls -A "$d" | tr "\\n" " ")"; '
        f"done; "
        f'touch "{directory}/proba-zapisu" 2>/dev/null && echo ZAPIS-W-CLI; echo KONIEC'
    )
    command, srodowisko, _ = cli_in_sandbox(
        settings,
        ["/usr/bin/bash", "-c", script],
        cli_environment(settings, run_dir, code=True),
        cwd=project,
        run_dir=run_dir,
        socket_directory=socket,
        join=None,
    )
    result = subprocess.run(
        command, env=srodowisko, capture_output=True, text=True, timeout=60, check=False
    )
    output = result.stdout + result.stderr
    assert "KONIEC" in output and "ZAPIS-W-CLI" not in output, output
    visible = {
        row.removeprefix("LS ").partition(": ")[0]: set(row.partition(": ")[2].split())
        for row in output.splitlines()
        if row.startswith("LS ")
    }
    expected = {"/danaco/uslugi": {route[0]}}
    for i in range(1, len(route)):
        expected[str(services.joinpath(*route[:i]))] = {route[i]}
    expected[str(directory)] = {entry.name for entry in directory.iterdir()}
    assert visible == expected, output


def test_system_not_visible_from_code_terminal(tmp_path: Path, monkeypatch) -> None:
    """Terminal modułu Kod: polecenie i środowisko z ``project_sandbox_command``."""
    from nexus_agent.sandbox.project_command import project_sandbox_command

    monkeypatch.setenv(*SERVER_VARIABLE)
    settings = Settings(data_dir=tmp_path / "dane", sandbox_network="host")
    project = tmp_path / "projekt"
    project.mkdir()
    command, srodowisko, join = project_sandbox_command(
        settings, project, ["/usr/bin/bash", "-c", VIEW_SCRIPT]
    )
    assert join is None
    result = subprocess.run(
        command, env=srodowisko, capture_output=True, text=True, timeout=60, check=False
    )
    _check_view(result.stdout + result.stderr, project, settings.work_dir)


def test_system_not_visible_from_run_program(harness, monkeypatch) -> None:  # type: ignore[no-untyped-def]
    """``run_program``: prawdziwe narzędzie, z pośrednikiem sieci jak w rozmowie."""
    from nexus_agent.tools.base import registry

    monkeypatch.setenv(*SERVER_VARIABLE)
    tool = registry.get("run_program")
    result = tool.handler(
        harness.context(), tool.parse({"command": "bash", "arguments": ["-c", VIEW_SCRIPT]})
    )
    _check_view(result.data["wyjscie"], harness.settings.data_dir)


def test_passwd_and_hosts_do_not_reveal_server(tmp_path: Path) -> None:
    """``passwd`` zna tylko bieżące konto, ``hosts`` i nazwa hosta nie zdradzają nazw serwera."""
    import pwd

    output = in_sandbox(
        "cut -d: -f1 /etc/passwd; echo ---; hostname; cat /etc/hosts; id -un", tmp_path
    )
    accounts, _, rest = output.partition("---")
    current = pwd.getpwuid(os.getuid()).pw_name
    assert set(accounts.split()) <= {"root", "nobody", current}
    assert current in rest.split(), "bieżące konto ma nazwę (git, java, ssh jej wymagają)"
    assert socket.gethostname() not in rest.split()


# --- token subskrypcji Claude --------------------------------------------------------------

TOKEN_PREFIX = "sk" + "-ant-oat01-"
TRIAL_TOKEN = TOKEN_PREFIX + "Q" * 12 + "W216ZNACZNIK"


#: Wzorzec znajduje token, ale sam go nie zawiera — inaczej trafiałby we własny wiersz polecenia.
TOKEN_PATTERN = "Q{12}W216ZNACZNI[K]"


def _token_probe_script(profile: Path, project: Path) -> str:
    """Zastępca CLI: czyta token z deskryptora, a jego potomek szuka go wszędzie w piaskownicy."""
    agent = (
        f"grep -lE '{TOKEN_PATTERN}' /proc/[0-9]*/environ /proc/[0-9]*/cmdline 2>/dev/null; "
        "for f in /proc/[0-9]*/fd/*; do "
        f'timeout 1 cat "$f" 2>/dev/null | grep -qaE \'{TOKEN_PATTERN}\' && echo "FD $f"; done; '
        f"grep -rlE '{TOKEN_PATTERN}' {profile} {project} 2>/dev/null; "
        f"env | grep -E '{TOKEN_PATTERN}'; ulimit -Hc; echo KONIEC-AGENTA"
    )
    return (
        'token=$(cat <&"$CLAUDE_CODE_OAUTH_TOKEN_FILE_DESCRIPTOR"); '
        f"echo \"$token\" | grep -qE '^{TOKEN_PREFIX}{TOKEN_PATTERN}$' && echo CLI-MA-TOKEN; "
        f"/usr/bin/bash -c {shlex.quote(agent)}"
    )


def test_agent_command_cannot_reach_token(tmp_path: Path) -> None:
    """Token idzie do CLI potokiem; polecenie Bash agenta nie znajdzie go nigdzie w piaskownicy.

    Zastępca CLI czyta token z deskryptora jak Claude Code, a jego proces potomny (polecenie
    agenta) przeszukuje zmienne i deskryptory wszystkich procesów, wiersze poleceń (także
    ``bwrap`` jako procesu 1) i profil CLI (w środku pusty tmpfs). Twardy limit zrzutu pamięci jest
    0, a ``ptrace`` rodzica blokuje Yama (``ptrace_scope`` ≥ 1).
    """
    from nexus_agent.engine.cli_command import cli_in_sandbox
    from nexus_agent.engine.cli_environment import cli_environment

    scope = Path("/proc/sys/kernel/yama/ptrace_scope")
    assert scope.is_file() and int(scope.read_text()) >= 1, (
        "kernel.yama.ptrace_scope musi być ≥ 1: inaczej polecenie agenta czyta pamięć procesu CLI"
    )
    settings = Settings(data_dir=tmp_path / "dane", claude_profile_dir=tmp_path / "profil")
    project, run_dir, socket = tmp_path / "projekt", tmp_path / "run", tmp_path / "gniazda"
    for directory in (settings.claude_profile_dir, project, run_dir, socket):
        directory.mkdir(parents=True)
    (settings.claude_profile_dir / "oauth-token").write_text(TRIAL_TOKEN + "\n", encoding="utf-8")
    cli_substitute = _token_probe_script(settings.claude_profile_dir.resolve(), project.resolve())
    command, srodowisko, pipe = cli_in_sandbox(
        settings,
        ["/usr/bin/bash", "-c", cli_substitute],
        cli_environment(settings, run_dir, code=True),
        cwd=project,
        run_dir=run_dir,
        socket_directory=socket,
        join=None,
    )
    assert pipe is not None
    try:
        result = subprocess.run(
            command,
            env=srodowisko,
            pass_fds=(pipe,),
            capture_output=True,
            text=True,
            timeout=60,
            check=False,
        )
    finally:
        os.close(pipe)
    assert TRIAL_TOKEN not in " ".join(command) and TRIAL_TOKEN not in str(srodowisko)
    lines = result.stdout.split()
    assert lines == ["CLI-MA-TOKEN", "0", "KONIEC-AGENTA"], result.stdout + result.stderr
    # Plik w profilu zostaje na dysku serwera nietknięty — w piaskownicy profilu po prostu nie ma.
    assert (settings.claude_profile_dir / "oauth-token").read_text(
        encoding="utf-8"
    ).strip() == TRIAL_TOKEN


def test_cli_profile_shows_only_sessions_of_this_account(tmp_path: Path, monkeypatch) -> None:
    """Profil CLI jest wspólny dla kont: cudze zapisy rozmów i pliki profilu nie są w zasięgu.

    Konto ma własny katalog konfiguracji CLI (``<profil>/konta/k<id>``) i katalog sesji
    (``CLAUDE_CODE_PROJECT_DIR_NAME``). Polecenie agenta widzi w profilu wyłącznie katalog sesji
    swojego konta i może w nim pisać (tam CLI zapisuje rozmowę, którą następna tura wznawia);
    zapis ląduje na dysku serwera. Rozmowy innego konta i stary wspólny katalog ``projects``
    znikają.
    """
    import uuid

    from nexus_agent.engine.cli_command import cli_in_sandbox
    from nexus_agent.engine.cli_environment import cli_environment
    from nexus_agent.engine.cli_sessions import account_key, account_session_directory

    # Profil ze ścieżką względną (domyślna ``dane/claude-profil``) też trafia do tmpfs, nie do
    # projektu.
    monkeypatch.chdir(tmp_path)
    settings = Settings(data_dir=tmp_path / "dane", claude_profile_dir=Path("profil"))
    profile = settings.claude_profile_dir
    my, foreign = uuid.uuid4(), uuid.uuid4()
    project, run_dir, socket = tmp_path / "projekt", tmp_path / "run", tmp_path / "gniazda"
    for directory in (
        profile / "projects" / "-stary-wspolny",
        account_session_directory(profile, foreign),
        project,
        run_dir,
        socket,
    ):
        directory.mkdir(parents=True)
    for path, text in (
        (account_session_directory(profile, foreign) / "rozmowa.jsonl", "cudza rozmowa\n"),
        (profile / "projects" / "-stary-wspolny" / "rozmowa.jsonl", "stara rozmowa\n"),
        (profile / ".claude.json", '{"oauthAccount": {"emailAddress": "wlasciciel@serwer"}}'),
    ):
        path.write_text(text, encoding="utf-8")
    sessions = account_session_directory(profile.resolve(), my)
    config = profile.resolve() / "konta" / account_key(my)
    script = (
        f"ls -A {profile.resolve()}; ls -A {profile.resolve()}/konta; "
        f"cat {profile.resolve()}/.claude.json 2>/dev/null; "
        f"echo zapis > {sessions}/nowa.jsonl && echo ZAPISANE; "
        '[ "$CLAUDE_CONFIG_DIR" = "' + str(config) + '" ] && echo KONFIGURACJA-KONTA'
    )
    command, srodowisko, _ = cli_in_sandbox(
        settings,
        ["/usr/bin/bash", "-c", script],
        cli_environment(settings, run_dir, code=True, owner=my),
        cwd=project,
        run_dir=run_dir,
        socket_directory=socket,
        join=None,
    )
    result = subprocess.run(
        command, env=srodowisko, capture_output=True, text=True, timeout=60, check=False
    )
    assert result.stdout.split() == ["konta", account_key(my), "ZAPISANE", "KONFIGURACJA-KONTA"], (
        result.stdout + result.stderr
    )
    assert (sessions / "nowa.jsonl").read_text(encoding="utf-8") == "zapis\n"

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
