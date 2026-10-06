"""Piaskownica agenta: co proces CLI widzi, a czego nie.

Instrukcja trybu Kod mówiła agentowi „nie wychodź poza katalog projektu”, ale ani Read, ani
Bash tego nie egzekwowały — wystarczyła ścieżka bezwzględna, żeby przeczytać kod Nexusa albo
cudzy projekt na serwerze. Te testy sprawdzają, że ograniczenie robi teraz jądro: w przestrzeni
montowań procesu CLI tamtych katalogów po prostu nie ma.

Bez działającego ``bwrap`` testy są pomijane — poza serwerem to normalne. Na serwerze
koordynator ustawia ``NEXUS_WYMAGAJ_PIASKOWNICY=1``: wtedy brak piaskownicy jest błędem
każdego testu, bo pominięcie przeszłoby po cichu tam, gdzie agent kont klientów odmawia pracy.
"""

from __future__ import annotations

import contextlib
import os
import shlex
import socket
import subprocess
import tempfile
from collections.abc import Iterator
from pathlib import Path

import pytest
from nexus_agent.config import Settings
from nexus_agent.engine import runner
from nexus_agent.sandbox import (
    bwrap,
    bwrap_constants,
    bwrap_overlay,
    bwrap_runtime,
    bwrap_secrets,
    sandbox_environment,
)
from nexus_agent.sandbox.policy import sandbox_active

REQUIRED = os.environ.get("NEXUS_WYMAGAJ_PIASKOWNICY", "") == "1"

pytestmark = pytest.mark.skipif(not REQUIRED and not bwrap_runtime.available(), reason="bwrap niedostępny")


@pytest.fixture(autouse=True)
def _required_sandbox() -> None:
    """Z ``NEXUS_WYMAGAJ_PIASKOWNICY=1`` niedziałający ``bwrap`` to błąd, nie pominięcie.

    Błąd w przygotowaniu testu, a nie przy imporcie modułu: błąd zbierania testów przerwałby
    cały przebieg pytest i ukrył wyniki pozostałych plików.
    """
    if REQUIRED and not bwrap_runtime.available():
        pytest.fail(
            "NEXUS_WYMAGAJ_PIASKOWNICY=1, a bwrap nie działa na tym serwerze — agent kont klientów "
            "odmawia pracy. Sprawdź pakiet bubblewrap i sysctl "
            "kernel.apparmor_restrict_unprivileged_userns (ma być 0).",
            pytrace=False,
        )


NEXUS_CODE = Path(runner.__file__).resolve()


def in_sandbox(command: str, project: Path) -> str:
    """Uruchamia polecenie powłoki w piaskownicy z jednym katalogiem do zapisu."""
    args = bwrap.command(
        bwrap_runtime.find_bwrap(),
        ["/usr/bin/sh", "-c", command],
        cwd=project,
        write=(project,),
    )
    result = subprocess.run(args, capture_output=True, text=True, timeout=60, check=False)
    return result.stdout + result.stderr


def test_user_project_is_visible(tmp_path: Path) -> None:
    (tmp_path / "notatka.txt").write_text("treść użytkownika\n", encoding="utf-8")
    assert "treść użytkownika" in in_sandbox("cat notatka.txt", tmp_path)


def test_nexus_code_is_invisible(tmp_path: Path) -> None:
    assert NEXUS_CODE.is_file(), "test nie ma sensu bez pliku odniesienia"
    output = in_sandbox(f"cat {NEXUS_CODE} 2>&1", tmp_path)
    assert "No such file" in output or "Nie ma" in output
    assert "Przebieg agenta" not in output


def test_other_server_projects_are_invisible(tmp_path: Path) -> None:
    """Na dysku stoją inne projekty, kod Nexusa i dane kont; agent jednego konta nie ma wstępu do żadnego.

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
    assert bwrap_constants.TOOLCHAIN.name in visible, f"piaskownica nie pokazała korzenia: {visible}"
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
    assert "bin" in in_sandbox("ls /danaco/programy", tmp_path)


def test_write_outside_given_directory_is_impossible(tmp_path: Path) -> None:
    output = in_sandbox("touch /usr/proba 2>&1; echo koniec", tmp_path)
    assert "koniec" in output
    assert not Path("/usr/proba").exists()


# --- sieć (KR-2) -------------------------------------------------------------------------


#: Usługi serwera na pętli zwrotnej: API Nexusa, Qdrant, serwer chmury.
SERVER_SERVICES = (8930, 6335, 8940)


def _trial(port: int) -> str:
    return f"(exec 3<>/dev/tcp/127.0.0.1/{port}) 2>/dev/null && echo {port}:polaczenie || echo {port}:brak"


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
    """Łącze pośrednika daje internet, ale pętli zwrotnej serwera nie — nawet na dozwolonym porcie."""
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
    monkeypatch.setenv("NEXUS_TAJNE", "sekret-do-wykrycia")
    monkeypatch.setenv("NEXUS_DATABASE_URL", "postgresql://ktos:haslo@host/baza")
    output = in_sandbox("env", tmp_path)
    assert "sekret-do-wykrycia" not in output
    assert "postgresql://" not in output
    visible = {row.split("=", 1)[0] for row in output.splitlines() if "=" in row}
    assert not {name for name in visible if name.startswith("NEXUS_")}
    # To, bez czego programy nie ruszą, zostaje.
    assert {"PATH", "HOME"} <= visible


def test_variables_list_builds_environment_from_scratch(monkeypatch) -> None:
    """Wykaz jest dodający, nie odejmujący — nowa zmienna nie przecieka sama z siebie."""
    monkeypatch.setenv("NEXUS_NOWA_ZMIENNA", "cokolwiek")
    clean = sandbox_environment.base_environment(home="/tmp/dom")
    assert "NEXUS_NOWA_ZMIENNA" not in clean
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
            "NEXUS_DATABASE_URL": "postgresql://ktos:haslo@host/baza",
            "NEXUS_PLATNOSCI_STRIPE_KLUCZ_PLIK": "/dane/stripe",
            "HOME": "/dom",
        }
    )
    assert clean["CLAUDE_CONFIG_DIR"] == "/profil"
    assert clean["CLAUDE_CODE_OAUTH_TOKEN"] == "token"
    assert clean["MCP_TIMEOUT"] == "1000"
    assert clean["HOME"] == "/dom"
    assert not [name for name in clean if name.startswith("NEXUS_")]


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
SERVER_VARIABLE = ("NEXUS_PROBA_W216", "wartosc-serwera-w216")

VIEW_SCRIPT = (
    "for p in " + " ".join(HIDDEN) + "; do "
    '[ -e "$p" ] && echo "WIDAC $p: $(ls -A "$p" 2>&1 | tr "\\n" " ")"; done; '
    "touch /danaco/programy/proba-w216 2>/dev/null && echo ZAPIS-W-PROGRAMACH; "
    "cat /etc/ssl/certs/ca-certificates.crt >/dev/null && echo CERTYFIKATY; "
    "grep -l wartosc-serwera-w21[6] /proc/[0-9]*/environ /proc/[0-9]*/cmdline 2>/dev/null; "
    "echo KONIEC"
)


def _check_view(output: str, *mounted: Path) -> None:
    """Nic z ``NIEWIDOCZNE`` nie istnieje — poza drogą do katalogu zadania, bez zawartości."""
    mounted = (*mounted, API_KEYS)
    assert "KONIEC" in output and "CERTYFIKATY" in output, output
    assert "ZAPIS-W-PROGRAMACH" not in output, "łańcuch narzędzi musi być tylko do odczytu"
    assert not Path("/danaco/programy/proba-w216").exists()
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
    from_danaco = [entry for entry in bwrap_constants.ALLOWED_ETC_PATHS if entry.split("/")[0] == "danaco"]
    assert from_danaco == ["danaco/klucze"]
    args = bwrap.command(bwrap_runtime.find_bwrap(), ["/usr/bin/true"], cwd=tmp_path, write=(tmp_path,))
    etc_danaco = {arg for arg in args if arg == "/etc/danaco" or arg.startswith("/etc/danaco/")}
    if not API_KEYS.is_dir():
        assert not etc_danaco, etc_danaco
        pytest.skip("na tym serwerze nie ma /etc/danaco/klucze")
    assert etc_danaco == {str(API_KEYS)}, etc_danaco
    trojki = [args[i : i + 3] for i in range(len(args) - 2)]
    assert ["--ro-bind", str(API_KEYS), str(API_KEYS)] in trojki
    assert not [t for t in trojki if t[0] == "--bind" and str(API_KEYS) in t[1:]], "klucze tylko do odczytu"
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
    result = subprocess.run(command, env=srodowisko, capture_output=True, text=True, timeout=60, check=False)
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
    """Z ``/danaco/uslugi`` widać wyłącznie drogę do katalogu wersji CLI, a w nim to, co leży na serwerze.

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
        f'for d in /danaco/uslugi {directories}; do echo "LS $d: $(ls -A "$d" | tr "\\n" " ")"; done; '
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
    result = subprocess.run(command, env=srodowisko, capture_output=True, text=True, timeout=60, check=False)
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
    result = subprocess.run(command, env=srodowisko, capture_output=True, text=True, timeout=60, check=False)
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

    output = in_sandbox("cut -d: -f1 /etc/passwd; echo ---; hostname; cat /etc/hosts; id -un", tmp_path)
    accounts, _, rest = output.partition("---")
    current = pwd.getpwuid(os.getuid()).pw_name
    assert set(accounts.split()) <= {"root", "nobody", current}
    assert current in rest.split(), "bieżące konto ma nazwę (git, java, ssh jej wymagają)"
    assert socket.gethostname() not in rest.split()


# --- token subskrypcji Claude --------------------------------------------------------------

TRIAL_TOKEN = "sk-ant-oat01-" + "Q" * 12 + "W216ZNACZNIK"
#: Wzorzec znajduje token, ale sam go nie zawiera — inaczej trafiałby we własny wiersz polecenia.
TOKEN_PATTERN = "Q{12}W216ZNACZNI[K]"


def test_agent_command_cannot_reach_token(tmp_path: Path) -> None:
    """Token idzie do CLI potokiem; polecenie Bash agenta nie znajdzie go nigdzie w piaskownicy.

    Zastępca CLI czyta token z deskryptora jak Claude Code, a jego proces potomny (polecenie
    agenta) przeszukuje zmienne i deskryptory wszystkich procesów, wiersze poleceń (także
    ``bwrap`` jako procesu 1) i profil CLI (w środku pusty tmpfs). Twardy limit zrzutu pamięci jest 0,
    a ``ptrace`` rodzica blokuje Yama (``ptrace_scope`` ≥ 1).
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
    profile = settings.claude_profile_dir.resolve()
    agent = (
        f"grep -lE '{TOKEN_PATTERN}' /proc/[0-9]*/environ /proc/[0-9]*/cmdline 2>/dev/null; "
        "for f in /proc/[0-9]*/fd/*; do "
        f'timeout 1 cat "$f" 2>/dev/null | grep -qaE \'{TOKEN_PATTERN}\' && echo "FD $f"; done; '
        f"grep -rlE '{TOKEN_PATTERN}' {profile} {project.resolve()} 2>/dev/null; "
        f"env | grep -E '{TOKEN_PATTERN}'; ulimit -Hc; echo KONIEC-AGENTA"
    )
    cli_substitute = (
        'token=$(cat <&"$CLAUDE_CODE_OAUTH_TOKEN_FILE_DESCRIPTOR"); '
        f"echo \"$token\" | grep -qE '^sk-ant-oat01-{TOKEN_PATTERN}$' && echo CLI-MA-TOKEN; "
        f"/usr/bin/bash -c {shlex.quote(agent)}"
    )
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
    assert (settings.claude_profile_dir / "oauth-token").read_text(encoding="utf-8").strip() == TRIAL_TOKEN


def test_cli_profile_shows_only_sessions_of_this_account(tmp_path: Path, monkeypatch) -> None:
    """Profil CLI jest wspólny dla kont: cudze zapisy rozmów i pliki profilu nie są w zasięgu.

    Konto ma własny katalog konfiguracji CLI (``<profil>/konta/k<id>``) i katalog sesji
    (``CLAUDE_CODE_PROJECT_DIR_NAME``). Polecenie agenta widzi w profilu wyłącznie katalog sesji
    swojego konta i może w nim pisać (tam CLI zapisuje rozmowę, którą następna tura wznawia);
    zapis ląduje na dysku serwera. Rozmowy innego konta i stary wspólny katalog ``projects`` znikają.
    """
    import uuid

    from nexus_agent.engine.cli_command import cli_in_sandbox
    from nexus_agent.engine.cli_environment import cli_environment
    from nexus_agent.engine.cli_sessions import account_key, account_session_directory

    # Profil ze ścieżką względną (domyślna ``dane/claude-profil``) też trafia do tmpfs, nie do projektu.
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
    (account_session_directory(profile, foreign) / "rozmowa.jsonl").write_text(
        "cudza rozmowa\n", encoding="utf-8"
    )
    (profile / "projects" / "-stary-wspolny" / "rozmowa.jsonl").write_text(
        "stara rozmowa\n", encoding="utf-8"
    )
    (profile / ".claude.json").write_text(
        '{"oauthAccount": {"emailAddress": "wlasciciel@serwer"}}', encoding="utf-8"
    )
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
    result = subprocess.run(command, env=srodowisko, capture_output=True, text=True, timeout=60, check=False)
    assert result.stdout.split() == ["konta", account_key(my), "ZAPISANE", "KONFIGURACJA-KONTA"], (
        result.stdout + result.stderr
    )
    assert (sessions / "nowa.jsonl").read_text(encoding="utf-8") == "zapis\n"


# --- sekrety łańcucha narzędzi (Z24) ------------------------------------------------------


def _chain_with_secrets(directory: Path) -> dict[str, str]:
    """Atrapa łańcucha narzędzi: pliki z sekretami i pliki potrzebne programom (ścieżka → treść)."""
    files = {
        "web/sklep/program/.env": "APP_SECRET=tajne\n",
        "web/sklep/program/.env.example": "APP_SECRET=\n",
        "web/sklep/program/config/credentials.yml": "klucz: tajne\n",
        "web/calcom/program/gh.env": "GH_TOKEN=tajne\n",
        "web/prywatny/.npmrc": "//registry.npmjs.org/:_authToken=tajne\n",
        "web/plane/program/.npmrc": "node-linker=hoisted\n",
        "kod/go/go/go.env": "GOTOOLCHAIN=local\n",
        "obraz/model/tokenizer.json": '{"model": "bpe"}\n',
        "bezpieczenstwo/semgrep/reguly/secrets/detected-generic-secret.yaml": "rules: []\n",
        "zasoby/szablon/zrodlo/.env": "NEXT_PUBLIC_ADRES=http://localhost\n",
        "bin/slowa-kluczowe": "#!/bin/sh\necho frazy\n",
    }
    for path, content in files.items():
        file = directory / path
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text(content, encoding="utf-8")
    (directory / "bin" / "slowa-kluczowe").chmod(0o755)
    # Dowiązanie do sekretu: zasłania się sam plik, a dowiązanie nie psuje startu piaskownicy.
    (directory / "web" / "sklep" / "program" / "link.env").symlink_to(".env")
    return files


def test_sandbox_masks_program_secrets(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Pliki z sekretami łańcucha narzędzi są w piaskownicy puste; pliki potrzebne programom — nie.

    ``.env`` wydań wzorcowych, ``gh.env``, dane logowania do rejestru i plik ``credentials.yml``
    znikają z zasięgu agenta. Zostają: ``go.env``, ``tokenizer.json``, ustawienia pnpm w ``.npmrc``,
    reguły semgrep z „secret” w nazwie, program z „klucz” w nazwie, wzór ``.env.example``
    i publiczne szablony z ``zasoby``.
    """
    chain, project = tmp_path / "programy", tmp_path / "projekt"
    project.mkdir()
    files = _chain_with_secrets(chain)
    monkeypatch.setattr(bwrap_constants, "TOOLCHAIN", chain)
    bwrap_secrets.forget_secrets()
    try:
        script = "; ".join(f"printf '%s %s\\n' {path} $(wc -c < {chain / path})" for path in files)
        sizes = dict(line.split() for line in in_sandbox(script, project).splitlines())
        covered = {path for path, size in sizes.items() if size == "0"}
        assert covered == {
            "web/sklep/program/.env",
            "web/sklep/program/config/credentials.yml",
            "web/calcom/program/gh.env",
            "web/prywatny/.npmrc",
        }, sizes
        assert set(sizes) == set(files)
        # Przez dowiązanie też widać pusty plik — i dowiązanie nie przerywa startu piaskownicy.
        assert in_sandbox(f"wc -c < {chain}/web/sklep/program/link.env", project).strip() == "0"

        # Przełącznik wyłącza maskowanie (wyjście awaryjne, gdy wzorzec zabrał plik programowi).
        monkeypatch.setattr(bwrap_secrets, "enabled_masking", lambda: False)
        assert in_sandbox(f"cat {chain}/web/sklep/program/.env", project).strip() == "APP_SECRET=tajne"
    finally:
        bwrap_secrets.forget_secrets()


def test_secrets_list_cached_and_refreshed_in_background(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Start piaskownicy nie czeka na przeszukiwanie łańcucha: lista żyje kilka minut, potem
    odświeża się w tle, a do tego czasu obowiązuje poprzednia."""
    import time

    chain = tmp_path / "programy"
    _chain_with_secrets(chain)
    bwrap_secrets.forget_secrets()
    try:
        first = bwrap_secrets.secret_files(chain)
        assert chain / "web" / "calcom" / "program" / "gh.env" in first
        new = chain / "web" / "nowy" / ".env"
        new.parent.mkdir(parents=True)
        new.write_text("HASLO=x\n", encoding="utf-8")
        assert bwrap_secrets.secret_files(chain) == first, "świeża lista z pamięci"
        monkeypatch.setattr(bwrap_constants, "SECRETS_VALIDITY_S", 0.0)
        assert bwrap_secrets.secret_files(chain) == first, "przeterminowana — odświeżenie w tle"
        for _ in range(100):
            if new in bwrap_secrets.secret_files(chain):
                break
            time.sleep(0.05)
        assert new in bwrap_secrets.secret_files(chain)
    finally:
        bwrap_secrets.forget_secrets()


def test_first_secrets_scan_runs_once_for_parallel_calls(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Po starcie workera wiele zadań naraz pyta o listę sekretów: łańcuch przeszukuje się raz,
    a pozostałe wywołania czekają na ten wynik (przegląd P1 — skan idzie w wątku, nie w pętli)."""
    import threading
    import time

    chain = tmp_path / "programy"
    searches: list[Path] = []

    def free_search(root: Path) -> tuple[Path, ...]:
        searches.append(root)
        time.sleep(0.2)
        return (root / "gh.env",)

    monkeypatch.setattr(bwrap_secrets, "_search_secret", free_search)
    # Świeży stan modułu na czas testu (monkeypatch przywraca poprzedni): przy zakleszczeniu sprzątanie
    # nie czeka na blokadę, którą trzyma zawieszony wątek.
    monkeypatch.setattr(bwrap_secrets, "_secrets", {})
    monkeypatch.setattr(bwrap_secrets, "_refreshed_secrets", set())
    monkeypatch.setattr(bwrap_secrets, "_secret_lock", threading.Lock())
    monkeypatch.setattr(bwrap_secrets, "_first_search", threading.Lock())
    results: list[tuple[Path, ...]] = []
    errors: list[BaseException] = []

    def call() -> None:
        try:
            results.append(bwrap_secrets.secret_files(chain))
        except BaseException as error:  # noqa: BLE001 - błąd z wątku ma wyjść w teście, nie zginąć
            errors.append(error)

    # Wątki demoniczne: zakleszczenie oblewa test, zamiast zawiesić pytest (bramkę wydań).
    threads = [threading.Thread(target=call, daemon=True) for _ in range(6)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join(timeout=10)
    assert not any(thread.is_alive() for thread in threads), "zakleszczenie przy pierwszym przeszukaniu"
    assert errors == []
    assert searches == [chain]
    assert results == [(chain / "gh.env",)] * 6


def test_search_error_does_not_leave_empty_list(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Nieudane przeszukanie zapisywało pustą listę na 10 minut — piaskownica bez żadnej zasłony.
    Teraz błąd wychodzi do wywołującego (polecenie piaskownicy nie powstaje), a lista nie jest zapisana."""
    chain = tmp_path / "programy"
    attempts: list[int] = []

    def search(root: Path) -> tuple[Path, ...]:
        attempts.append(1)
        if len(attempts) == 1:
            raise PermissionError("katalog bez prawa odczytu")
        return (root / "a.env",)

    monkeypatch.setattr(bwrap_secrets, "_search_secret", search)
    bwrap_secrets.forget_secrets()
    try:
        with pytest.raises(PermissionError):
            bwrap_secrets.secret_files(chain)
        assert bwrap_secrets.secret_files(chain) == (chain / "a.env",)
    finally:
        bwrap_secrets.forget_secrets()


def test_file_without_check_permission_does_not_break_scan(tmp_path: Path) -> None:
    """Katalog z prawem odczytu, ale bez prawa przejścia: ``stat`` jego plików zgłasza EACCES. Taki plik
    jest pomijany (konto usługi i tak go nie przeczyta), a reszta łańcucha zostaje przeszukana."""
    import os

    chain = tmp_path / "programy"
    _chain_with_secrets(chain)
    closed = chain / "web" / "zamkniety"
    closed.mkdir()
    (closed / ".env").write_text("HASLO=x\n", encoding="utf-8")
    closed.chmod(0o444)
    try:
        if os.geteuid() == 0:
            pytest.skip("root przechodzi przez każdy katalog")
        list_ = bwrap_secrets._search_secret(chain)
        assert chain / "web" / "calcom" / "program" / "gh.env" in list_
    finally:
        closed.chmod(0o755)


def test_secrets_preparation_does_not_block_event_loop(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Pierwsze przeszukanie w kodzie asynchronicznym (terminal modułu Kod, przebieg CLI) idzie
    w wątku: w tym czasie pętla zdarzeń obsługuje inne zadania (przegląd P1, V3)."""
    import asyncio
    import time

    chain = tmp_path / "programy"
    chain.mkdir()
    monkeypatch.setattr(bwrap_constants, "TOOLCHAIN", chain)
    monkeypatch.setattr(bwrap_secrets, "enabled_masking", lambda: True)

    def free(_root: Path) -> tuple[Path, ...]:
        time.sleep(0.5)
        return ()

    monkeypatch.setattr(bwrap_secrets, "_search_secret", free)
    bwrap_secrets.forget_secrets()

    async def run() -> int:
        bars = 0

        async def heart() -> None:
            nonlocal bars
            while True:
                await asyncio.sleep(0.05)
                bars += 1

        task = asyncio.create_task(heart())
        await bwrap_secrets.prepare_secrets()
        task.cancel()
        return bars

    try:
        assert asyncio.run(run()) >= 5, "pętla zdarzeń stała w czasie przeszukania"
    finally:
        bwrap_secrets.forget_secrets()


@pytest.mark.skipif(
    not Path("/danaco/programy/kod/go/go/bin/go").is_file(), reason="brak łańcucha narzędzi serwera"
)
def test_toolchain_programs_work_with_masking(tmp_path: Path) -> None:
    """Go, Node i Python z łańcucha serwera ruszają w piaskownicy z zasłoniętymi sekretami,
    a plik ``tokenizer.json`` modelu i ``go.env`` zostają czytelne."""
    bwrap_secrets.forget_secrets()
    tokenizer = next(Path("/danaco/programy/modele").glob("*/tokenizer.json"), None)
    commands = [
        "/danaco/programy/kod/go/go/bin/go version",
        "/danaco/programy/kod/node/bin/node --version",
        "/danaco/programy/kod/python/srodowiska/narzedzia/bin/python3 --version",
        "test -s /danaco/programy/kod/go/go/go.env && echo GO-ENV",
    ]
    if tokenizer is not None:
        commands.append(f"test -s {tokenizer} && echo TOKENIZER")
    output = in_sandbox(" && ".join(commands), tmp_path)
    assert "go version go" in output and "GO-ENV" in output, output
    assert "Python 3" in output and "\nv" in f"\n{output}", output
    if tokenizer is not None:
        assert "TOKENIZER" in output


# --- zapis programów w piaskownicy (audyt zapisu programów) ----------------------------------


def test_programs_environment_redirects_writes_outside_toolchain(tmp_path: Path, monkeypatch) -> None:
    """Zmienne /etc/environment wskazujące katalogi do zapisu dostają katalog uruchomienia,
    zależności budów — pamięć konta; sekrety nie wchodzą wcale."""
    system = tmp_path / "environment"
    system.write_text(
        'PATH="/danaco/programy/bin:/usr/bin"\n'
        "CARGO_HOME=/danaco/programy/kod/rust/cargo\n"
        "PNPM_CONFIG_STORE_DIR=/danaco/programy/zasoby/pnpm/store\n"
        "GRADLE_USER_HOME=/danaco/cache/gradle\n"
        "GRADLE_RO_DEP_CACHE=/danaco/cache/gradle/caches\n"
        "JAVA_HOME=/danaco/programy/kod/java/jdk-21\n"
        "STRIPE_API_KEY=sk_live_nie\n",
        encoding="utf-8",
    )
    monkeypatch.setattr(bwrap_constants, "SYSTEM_ENVIRONMENT", system)
    home, memory = tmp_path / "dom", tmp_path / "pamiec"

    variables = sandbox_environment.program_environment(home, memory=memory)
    assert variables["PATH"] == "/danaco/programy/bin:/usr/bin"
    assert variables["CARGO_HOME"] == str(home / ".cargo")
    assert variables["GRADLE_USER_HOME"] == str(memory / "gradle")
    assert variables["PNPM_CONFIG_STORE_DIR"] == str(memory / "pnpm" / "store")
    assert variables["npm_config_cache"] == str(memory / "npm")
    maven = f"-Dmaven.repo.local={memory / 'maven'} -Dmaven.repo.local.tail=/danaco/cache/maven"
    assert variables["MAVEN_OPTS"] == maven
    # Wspólne pamięci tylko do odczytu i położenia SDK zostają.
    assert variables["GRADLE_RO_DEP_CACHE"] == "/danaco/cache/gradle/caches"
    assert variables["JAVA_HOME"] == "/danaco/programy/kod/java/jdk-21"
    assert "STRIPE_API_KEY" not in variables
    # Bez pamięci konta (konto próbne) zależności zostają w katalogu uruchomienia.
    without_memory = sandbox_environment.program_environment(home)
    assert without_memory["GRADLE_USER_HOME"].startswith(f"{home}/")
    assert all(not value.startswith(str(memory)) for value in without_memory.values())


def test_build_memory_separate_per_account_and_cleared_after_limit(tmp_path: Path, monkeypatch) -> None:
    one, second = (sandbox_environment.build_memory(tmp_path, account) for account in ("konto-a", "konto-b"))
    assert one != second and one.parent == second.parent
    assert (one.stat().st_mode & 0o777) == 0o700
    (one / "gradle").mkdir()
    (one / "gradle" / "duzy.bin").write_bytes(b"x" * 4096)
    (one / "dowiazanie").symlink_to("/usr/bin")  # nie liczone, nie śledzone
    # W limicie albo przed upływem okna sprawdzania — pamięć zostaje.
    monkeypatch.setattr(bwrap_constants, "BUILD_MEMORY_LIMIT_B", 1024)
    assert (sandbox_environment.build_memory(tmp_path, "konto-a") / "gradle" / "duzy.bin").is_file()
    monkeypatch.setattr(bwrap_constants, "BUILD_MEMORY_CHECK_S", 0.0)
    after_limit = sandbox_environment.build_memory(tmp_path, "konto-a")
    assert after_limit == one and after_limit.is_dir() and not (after_limit / "gradle").exists()
    assert second.is_dir()
    assert Path("/usr/bin").is_dir()


def test_sdk_write_redirects_without_program_copy(tmp_path: Path) -> None:
    """Blokada Fluttera (podpięty pusty plik) i warstwy overlay nad wtyczką Gradle Fluttera
    i ``lighthouse/.tmp``: program dopisuje w swoim katalogu, zapis ląduje w katalogu zadania,
    źródła zostają tylko do odczytu, a program w łańcuchu się nie zmienia — bez kopii programu."""
    lock = bwrap_constants.SDK_WRITE[0][0]
    plugin = bwrap_constants.GRADLE_PLUGIN
    lighthouse = bwrap_constants.LIGHTHOUSE_TMP
    if not (lock.is_file() and plugin.is_dir() and lighthouse.is_dir()):
        pytest.skip("brak Fluttera i Lighthouse w łańcuchu narzędzi tej maszyny")
    directory = tmp_path / "zadanie"
    directory.mkdir()
    place = bwrap_overlay.sdk_write(Path(tempfile.mkdtemp(dir=tmp_path)))
    overlays = {m.target: m for m in place if isinstance(m, bwrap_overlay.Overlay)}
    files = [m for m in place if not isinstance(m, bwrap_overlay.Overlay)]
    assert [target for _, target in files] == [lock]
    assert set(overlays) == {plugin, lighthouse}
    # Nic nie jest kopiowane: blokada pusta, warstwy puste.
    assert files[0][0].stat().st_size == 0
    assert all(not any(n.upper.iterdir()) and not any(n.work.iterdir()) for n in overlays.values())
    przed = sorted(p.name for p in plugin.iterdir())
    before_lh = sorted(p.name for p in lighthouse.iterdir())
    args = bwrap.command(
        bwrap_runtime.find_bwrap(),
        [
            "/usr/bin/sh",
            "-c",
            f"touch {lock} && echo BLOKADA; "
            f"mkdir -p {plugin}/build/proba {plugin}/.gradle && echo WTYCZKA; "
            f"test -f {plugin}/settings.gradle.kts && echo SKRYPTY; "
            f"touch {plugin}/settings.gradle.kts 2>/dev/null || echo ZRODLA_TYLKO_ODCZYT; "
            f"echo raport > {lighthouse}/raport.json && echo LIGHTHOUSE",
        ],
        cwd=directory,
        write=(directory,),
        files=place,
    )
    assert "--overlay-src" in args
    result = subprocess.run(args, capture_output=True, text=True, timeout=60, check=False)
    expected = ["BLOKADA", "WTYCZKA", "SKRYPTY", "ZRODLA_TYLKO_ODCZYT", "LIGHTHOUSE"]
    assert result.stdout.split() == expected, result.stdout + result.stderr
    # Program w łańcuchu bez zmian, zapis w górnych warstwach zadania.
    assert sorted(p.name for p in plugin.iterdir()) == przed
    assert sorted(p.name for p in lighthouse.iterdir()) == before_lh
    assert (overlays[plugin].upper / "build" / "proba").is_dir()
    assert (overlays[lighthouse].upper / "raport.json").read_text() == "raport\n"
    # Katalog roboczy overlay (jądro zakłada w nim ``work`` z prawami 000) też da się usunąć.
    task = next(iter(overlays.values())).upper.parent.parent
    bwrap_overlay.delete_tree(task)
    assert not task.exists()


def test_chrome_gpg_and_account_memory_in_sandbox(tmp_path: Path) -> None:
    """Chrome działa z nakładki (bez własnej piaskownicy), gpg-agent ma katalog gniazd,
    a pamięci kont serwera w /danaco/cache są puste."""
    home = tmp_path / "dom"
    variables = bwrap_overlay.chrome_overlay(home / ".bin")
    if not variables:
        pytest.skip("brak Chrome na tej maszynie")
    assert {variables[name] for name in bwrap_constants.CHROME_VARIABLES} == {str(home / ".bin" / "chrome")}
    script = (
        '"$CHROME_PATH" --headless=new --dump-dom "data:text/html,<p>strona-ok</p>" 2>/dev/null; '
        'test -d "/run/user/$(id -u)" && echo GNIAZDA; '
        f"echo KONTA; ls -A {bwrap_constants.ACCOUNT_MEMORY}"
    )
    args = bwrap.command(
        bwrap_runtime.find_bwrap(),
        ["/usr/bin/sh", "-c", script],
        cwd=tmp_path,
        write=(tmp_path,),
        read=(bwrap_constants.SERVER_MEMORY,),
        process_environment=sandbox_environment.base_environment({**variables, "HOME": str(home)}),
    )
    result = subprocess.run(args, capture_output=True, text=True, timeout=120, check=False)
    assert "strona-ok" in result.stdout and "GNIAZDA" in result.stdout, result.stdout + result.stderr
    # Widać najwyżej drogę do katalogu zadania, gdy test biegnie w pamięci konta (TMPDIR serwera).
    route = (
        {tmp_path.resolve().relative_to(bwrap_constants.ACCOUNT_MEMORY).parts[0]}
        if tmp_path.resolve().is_relative_to(bwrap_constants.ACCOUNT_MEMORY)
        else set()
    )
    assert set(result.stdout.split("KONTA")[-1].split()) <= route, "pamięci kont serwera mają być niewidoczne"


def test_java_gets_network_relay(tmp_path: Path) -> None:
    """Java nie czyta ``HTTPS_PROXY``: Maven dostaje przekaźnik w ``MAVEN_OPTS`` (transport
    ``wagon``), Gradle — w ``gradle.properties``, zakładanym bez podążania za dowiązaniami."""
    from nexus_agent.sandbox import network_proxy

    join = network_proxy.Join()
    try:
        args = bwrap.command(
            bwrap_runtime.find_bwrap(),
            ["/usr/bin/true"],
            cwd=tmp_path,
            write=(tmp_path,),
            proxy=join,
            process_environment={"PATH": "/usr/bin", "MAVEN_OPTS": "-Dmaven.repo.local=/r"},
        )
    finally:
        join.close()
    maven = args[args.index("MAVEN_OPTS") + 1]
    assert maven.startswith("-Dmaven.repo.local=/r ") and "-Dhttps.proxyPort=3128" in maven
    assert "-Dmaven.resolver.transport=wagon" in maven

    gradle = tmp_path / "pamiec" / "gradle"
    sandbox_environment.gradle_settings(gradle)
    content = (gradle / "gradle.properties").read_text(encoding="utf-8")
    assert "systemProp.https.proxyHost=127.0.0.1" in content and "systemProp.https.proxyPort=3128" in content
    (gradle / "gradle.properties").write_text("org.gradle.jvmargs=-Xmx1g\n", encoding="utf-8")
    sandbox_environment.gradle_settings(gradle)  # plik użytkownika zostaje
    assert (gradle / "gradle.properties").read_text(encoding="utf-8") == "org.gradle.jvmargs=-Xmx1g\n"
    # Dowiązanie podłożone w miejscu katalogu (albo pliku) nie kieruje zapisu poza pamięć.
    target = tmp_path / "poza"
    target.mkdir()
    substituted = tmp_path / "inna" / "gradle"
    substituted.parent.mkdir()
    substituted.symlink_to(target)
    sandbox_environment.gradle_settings(substituted)
    assert not (target / "gradle.properties").exists()
    (gradle / "gradle.properties").unlink()
    (gradle / "gradle.properties").symlink_to(target / "plik")
    sandbox_environment.gradle_settings(gradle)
    assert not (target / "plik").exists()
