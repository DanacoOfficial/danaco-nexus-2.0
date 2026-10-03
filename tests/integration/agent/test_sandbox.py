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

from nexus.agent import piaskownica
from nexus.agent.runner import piaskownica_wlaczona
from nexus.config import Settings

WYMAGANA = os.environ.get("NEXUS_WYMAGAJ_PIASKOWNICY", "") == "1"

pytestmark = pytest.mark.skipif(not WYMAGANA and not piaskownica.dostepna(), reason="bwrap niedostępny")


@pytest.fixture(autouse=True)
def _piaskownica_wymagana() -> None:
    """Z ``NEXUS_WYMAGAJ_PIASKOWNICY=1`` niedziałający ``bwrap`` to błąd, nie pominięcie.

    Błąd w przygotowaniu testu, a nie przy imporcie modułu: błąd zbierania testów przerwałby
    cały przebieg pytest i ukrył wyniki pozostałych plików.
    """
    if WYMAGANA and not piaskownica.dostepna():
        pytest.fail(
            "NEXUS_WYMAGAJ_PIASKOWNICY=1, a bwrap nie działa na tym serwerze — agent kont klientów "
            "odmawia pracy. Sprawdź pakiet bubblewrap i sysctl "
            "kernel.apparmor_restrict_unprivileged_userns (ma być 0).",
            pytrace=False,
        )


KOD_NEXUSA = Path(__file__).resolve().parents[1] / "nexus" / "agent" / "runner.py"


def w_piaskownicy(polecenie: str, projekt: Path) -> str:
    """Uruchamia polecenie powłoki w piaskownicy z jednym katalogiem do zapisu."""
    args = piaskownica.polecenie(
        piaskownica.znajdz_bwrap(),
        ["/usr/bin/sh", "-c", polecenie],
        cwd=projekt,
        zapis=(projekt,),
    )
    wynik = subprocess.run(args, capture_output=True, text=True, timeout=60, check=False)
    return wynik.stdout + wynik.stderr


def test_projekt_uzytkownika_jest_widoczny(tmp_path: Path) -> None:
    (tmp_path / "notatka.txt").write_text("treść użytkownika\n", encoding="utf-8")
    assert "treść użytkownika" in w_piaskownicy("cat notatka.txt", tmp_path)


def test_kod_nexusa_jest_niewidoczny(tmp_path: Path) -> None:
    assert KOD_NEXUSA.is_file(), "test nie ma sensu bez pliku odniesienia"
    wyjscie = w_piaskownicy(f"cat {KOD_NEXUSA} 2>&1", tmp_path)
    assert "No such file" in wyjscie or "Nie ma" in wyjscie
    assert "Przebieg agenta" not in wyjscie


def test_pozostale_projekty_serwera_sa_niewidoczne(tmp_path: Path) -> None:
    """Na dysku stoją inne projekty, kod Nexusa i dane kont; agent jednego konta nie ma wstępu do żadnego.

    Korzeń drzewa serwera wyznacza konfiguracja piaskownicy (katalog nad ``TOOLCHAIN``), a nie
    ścieżka zapisana w teście: układ katalogów różni się między serwerami, a test ma sprawdzać
    na każdym, zamiast pomijać się po cichu. Z korzenia widać wyłącznie łańcuch narzędzi i drogę
    do katalogu roboczego. Sama droga musi istnieć, więc jej kolejne człony są w piaskownicy
    widoczne jako puste katalogi. Liczy się to, że nic poza wskazanym katalogiem nie ma
    zawartości — i to sprawdza ten test.
    """
    if not piaskownica.TOOLCHAIN.is_dir():
        pytest.skip("brak łańcucha narzędzi serwera")
    korzen = piaskownica.TOOLCHAIN.parent
    widoczne = set(w_piaskownicy(f"ls -A {korzen} 2>&1", tmp_path).split())
    na_dysku = {p.name for p in korzen.iterdir()} - {piaskownica.TOOLCHAIN.name}
    assert piaskownica.TOOLCHAIN.name in widoczne, f"piaskownica nie pokazała korzenia: {widoczne}"
    assert na_dysku, "test nie ma sensu, gdy obok łańcucha narzędzi nic nie leży"
    # Katalog roboczy leży czasem pod korzeniem (bramka z sesji agenta ustawia TMPDIR w .tmp
    # projektu): wtedy jego człony są widoczne, ale tylko jako droga — bez zawartości.
    roboczy = tmp_path.resolve()
    droga = roboczy.relative_to(korzen).parts if roboczy.is_relative_to(korzen) else ()
    obce = (widoczne & na_dysku) - set(droga[:1])
    assert not obce, f"agent widzi cudze katalogi serwera: {obce}"
    for glebokosc in range(1, len(droga)):
        poziom = korzen.joinpath(*droga[:glebokosc])
        wnetrze = w_piaskownicy(f"ls -A {poziom} 2>&1", tmp_path).split()
        assert wnetrze == [droga[glebokosc]], f"w {poziom} widać więcej niż drogę: {wnetrze}"


def test_lancuch_narzedzi_zostaje_dostepny(tmp_path: Path) -> None:
    """Bez programów serwera moduł Kod nie miałby czym budować ani testować."""
    assert "bin" in w_piaskownicy("ls /danaco/programy", tmp_path)


def test_zapis_poza_wskazanym_katalogiem_jest_niemozliwy(tmp_path: Path) -> None:
    wyjscie = w_piaskownicy("touch /usr/proba 2>&1; echo koniec", tmp_path)
    assert "koniec" in wyjscie
    assert not Path("/usr/proba").exists()


# --- sieć (KR-2) -------------------------------------------------------------------------


#: Usługi serwera na pętli zwrotnej: API Nexusa, Qdrant, serwer chmury.
USLUGI_SERWERA = (8930, 6335, 8940)


def _proba(port: int) -> str:
    return f"(exec 3<>/dev/tcp/127.0.0.1/{port}) 2>/dev/null && echo {port}:polaczenie || echo {port}:brak"


@contextlib.contextmanager
def _nasluch() -> Iterator[int]:
    """Własny serwer na pętli zwrotnej hosta — usługi serwera nie muszą akurat działać."""
    with socket.create_server(("127.0.0.1", 0)) as serwer:
        yield serwer.getsockname()[1]


def test_petla_zwrotna_serwera_jest_poza_zasiegiem(tmp_path: Path) -> None:
    """Domyślna piaskownica nie ma sieci hosta: API, Qdrant i chmura są nieosiągalne."""
    with _nasluch() as port:
        with socket.create_connection(("127.0.0.1", port), timeout=5):
            pass  # z hosta port jest osiągalny — inaczej test niczego by nie dowodził
        porty = (port, *USLUGI_SERWERA)
        wyjscie = w_piaskownicy("; ".join(_proba(p) for p in porty), tmp_path)
    assert wyjscie.split() == [f"{p}:brak" for p in porty]


def test_przez_posrednika_tez_nie_ma_drogi_do_uslug_serwera(tmp_path: Path, monkeypatch) -> None:
    """Łącze pośrednika daje internet, ale pętli zwrotnej serwera nie — nawet na dozwolonym porcie."""
    from nexus.agent import posrednik_sieci

    with _nasluch() as port:
        monkeypatch.setattr(posrednik_sieci, "porty_dozwolone", lambda: frozenset({80, 443, port}))
        skrypt = (
            f"{_proba(port)}; echo $HTTPS_PROXY; "
            "exec 3<>/dev/tcp/127.0.0.1/3128; "
            f"printf 'CONNECT 127.0.0.1:{port} HTTP/1.1\\r\\n\\r\\n' >&3; head -c 12 <&3; echo"
        )
        with posrednik_sieci.Lacze() as lacze:
            args = piaskownica.polecenie(
                piaskownica.znajdz_bwrap(),
                ["/usr/bin/bash", "-c", skrypt],
                cwd=tmp_path,
                zapis=(tmp_path,),
                posrednik=lacze,
            )
            wynik = subprocess.run(args, capture_output=True, text=True, timeout=60, check=False)
    oczekiwane = [f"{port}:brak", "http://127.0.0.1:3128", "HTTP/1.1 403"]
    assert wynik.stdout.splitlines() == oczekiwane, wynik.stderr


def test_ustawienie_wylacza_piaskownice() -> None:
    assert piaskownica_wlaczona(Settings(agent_piaskownica=False)) is False


# --- środowisko procesu ------------------------------------------------------------------


def test_srodowisko_serwera_nie_wchodzi_do_piaskownicy(tmp_path: Path, monkeypatch) -> None:
    """W środowisku procesu roboczego stoi adres bazy i ścieżki do plików z kluczami.

    `bwrap` bez `--clearenv` dziedziczy je w całości, a program uruchomiony w piaskownicy
    (`node -p process.env`, `python -c "import os;print(os.environ)"`) wypisuje je jednym
    poleceniem. Sekretów i tak nie widać — ale adresy, ścieżki i nazwy usług wewnętrznych
    to wyciek, którego nie musi być.
    """
    monkeypatch.setenv("NEXUS_TAJNE", "sekret-do-wykrycia")
    monkeypatch.setenv("NEXUS_DATABASE_URL", "postgresql://ktos:haslo@host/baza")
    wyjscie = w_piaskownicy("env", tmp_path)
    assert "sekret-do-wykrycia" not in wyjscie
    assert "postgresql://" not in wyjscie
    widoczne = {wiersz.split("=", 1)[0] for wiersz in wyjscie.splitlines() if "=" in wiersz}
    assert not {nazwa for nazwa in widoczne if nazwa.startswith("NEXUS_")}
    # To, bez czego programy nie ruszą, zostaje.
    assert {"PATH", "HOME"} <= widoczne


def test_wykaz_zmiennych_buduje_srodowisko_od_zera(monkeypatch) -> None:
    """Wykaz jest dodający, nie odejmujący — nowa zmienna nie przecieka sama z siebie."""
    monkeypatch.setenv("NEXUS_NOWA_ZMIENNA", "cokolwiek")
    czyste = piaskownica.srodowisko(dom="/tmp/dom")
    assert "NEXUS_NOWA_ZMIENNA" not in czyste
    assert czyste["HOME"] == "/tmp/dom" and czyste["TMPDIR"] == "/tmp/dom"
    assert czyste["PATH"]


def test_srodowisko_cli_przepuszcza_tylko_ustawienia_cli() -> None:
    """Proces CLI dostaje swoje zmienne; konfiguracja Nexusa zostaje po stronie serwera."""
    from nexus.agent.runner import srodowisko_cli

    czyste = srodowisko_cli(
        {
            "CLAUDE_CONFIG_DIR": "/profil",
            "CLAUDE_CODE_OAUTH_TOKEN": "token",
            "MCP_TIMEOUT": "1000",
            "NEXUS_DATABASE_URL": "postgresql://ktos:haslo@host/baza",
            "NEXUS_PLATNOSCI_STRIPE_KLUCZ_PLIK": "/dane/stripe",
            "HOME": "/dom",
        }
    )
    assert czyste["CLAUDE_CONFIG_DIR"] == "/profil"
    assert czyste["CLAUDE_CODE_OAUTH_TOKEN"] == "token"
    assert czyste["MCP_TIMEOUT"] == "1000"
    assert czyste["HOME"] == "/dom"
    assert not [nazwa for nazwa in czyste if nazwa.startswith("NEXUS_")]


# --- wgląd w system i konfigurację serwera (W2-16) -----------------------------------------

#: Ścieżki, których z żadnej piaskownicy nie widać: konfiguracja serwera i usług, dane kont,
#: katalogi domowe i dzienniki. ``/danaco/nexus`` poza przestrzenią zadania też nie.
NIEWIDOCZNE = (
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
KLUCZE_API = Path("/etc/danaco/klucze")
#: Znacznik zmiennej procesu roboczego — nie może się pojawić nigdzie w piaskownicy.
ZMIENNA_SERWERA = ("NEXUS_PROBA_W216", "wartosc-serwera-w216")

SKRYPT_WGLADU = (
    "for p in " + " ".join(NIEWIDOCZNE) + "; do "
    '[ -e "$p" ] && echo "WIDAC $p: $(ls -A "$p" 2>&1 | tr "\\n" " ")"; done; '
    "touch /danaco/programy/proba-w216 2>/dev/null && echo ZAPIS-W-PROGRAMACH; "
    "cat /etc/ssl/certs/ca-certificates.crt >/dev/null && echo CERTYFIKATY; "
    "grep -l wartosc-serwera-w21[6] /proc/[0-9]*/environ /proc/[0-9]*/cmdline 2>/dev/null; "
    "echo KONIEC"
)


def _sprawdz_wglad(wyjscie: str, *zamontowane: Path) -> None:
    """Nic z ``NIEWIDOCZNE`` nie istnieje — poza drogą do katalogu zadania, bez zawartości."""
    zamontowane = (*zamontowane, KLUCZE_API)
    assert "KONIEC" in wyjscie and "CERTYFIKATY" in wyjscie, wyjscie
    assert "ZAPIS-W-PROGRAMACH" not in wyjscie, "łańcuch narzędzi musi być tylko do odczytu"
    assert not Path("/danaco/programy/proba-w216").exists()
    assert "/proc/" not in wyjscie, f"środowisko serwera widać w procesie piaskownicy: {wyjscie}"
    for wiersz in wyjscie.splitlines():
        if not wiersz.startswith("WIDAC "):
            continue
        sciezka, _, zawartosc = wiersz.removeprefix("WIDAC ").partition(": ")
        # Droga do zamontowanego katalogu musi istnieć, ale pokazuje wyłącznie swój kolejny człon.
        drogi = {
            katalog.resolve().relative_to(sciezka).parts[0]
            for katalog in zamontowane
            if katalog.resolve().is_relative_to(sciezka) and katalog.resolve() != Path(sciezka)
        }
        assert drogi and set(zawartosc.split()) <= drogi, f"w piaskownicy widać {sciezka}: {zawartosc}"


def test_z_etc_danaco_montowany_jest_tylko_katalog_kluczy_api(tmp_path: Path) -> None:
    """Z ``/etc/danaco`` do piaskownicy wchodzi wyłącznie ``klucze`` — tylko do odczytu."""
    z_danaco = [wpis for wpis in piaskownica.ETC_DOZWOLONE if wpis.split("/")[0] == "danaco"]
    assert z_danaco == ["danaco/klucze"]
    args = piaskownica.polecenie(
        piaskownica.znajdz_bwrap(), ["/usr/bin/true"], cwd=tmp_path, zapis=(tmp_path,)
    )
    etc_danaco = {arg for arg in args if arg == "/etc/danaco" or arg.startswith("/etc/danaco/")}
    if not KLUCZE_API.is_dir():
        assert not etc_danaco, etc_danaco
        pytest.skip("na tym serwerze nie ma /etc/danaco/klucze")
    assert etc_danaco == {str(KLUCZE_API)}, etc_danaco
    trojki = [args[i : i + 3] for i in range(len(args) - 2)]
    assert ["--ro-bind", str(KLUCZE_API), str(KLUCZE_API)] in trojki
    assert not [t for t in trojki if t[0] == "--bind" and str(KLUCZE_API) in t[1:]], "klucze tylko do odczytu"
    pliki = sorted(plik.name for plik in KLUCZE_API.iterdir() if plik.is_file())
    # Treści kluczy nie wypisujemy — tylko to, czy da się je odczytać.
    wyjscie = w_piaskownicy(
        "ls -A /etc/danaco; echo ---; ls -A /etc/danaco/klucze; echo ---; "
        'for p in /etc/danaco/klucze/*; do cat "$p" >/dev/null && echo CZYTELNY; done; '
        "touch /etc/danaco/klucze/proba 2>/dev/null && echo ZAPIS; echo KONIEC",
        tmp_path,
    )
    danaco, klucze, reszta = wyjscie.split("---\n")
    assert danaco.split() == ["klucze"], wyjscie
    assert sorted(klucze.split()) == pliki, wyjscie
    assert reszta.split().count("CZYTELNY") == len(pliki), wyjscie
    assert "ZAPIS" not in reszta and "KONIEC" in reszta, wyjscie
    assert not (KLUCZE_API / "proba").exists()


def test_z_piaskownicy_cli_nie_widac_systemu(tmp_path: Path, monkeypatch) -> None:
    """Proces CLI agenta: ta sama piaskownica, którą buduje ``_run_cli``."""
    from nexus.agent.runner import cli_environment, cli_w_piaskownicy, katalog_cli

    monkeypatch.setenv(*ZMIENNA_SERWERA)
    settings = Settings(data_dir=tmp_path / "dane", claude_profile_dir=tmp_path / "profil")
    projekt, run_dir, gniazda = tmp_path / "projekt", tmp_path / "run", tmp_path / "gniazda"
    for katalog in (settings.claude_profile_dir, projekt, run_dir, gniazda):
        katalog.mkdir(parents=True)
    polecenie, srodowisko, potok = cli_w_piaskownicy(
        settings,
        ["/usr/bin/bash", "-c", SKRYPT_WGLADU],
        cli_environment(settings, run_dir, code=True),
        cwd=projekt,
        run_dir=run_dir,
        katalog_gniazda=gniazda,
        lacze=None,
    )
    assert potok is None, "bez pliku z tokenem nie ma czego przekazywać"
    wynik = subprocess.run(polecenie, env=srodowisko, capture_output=True, text=True, timeout=60, check=False)
    # Katalog wersji CLI wchodzi do piaskownicy tylko do odczytu, pod swoją ścieżką: jego droga
    # (/danaco/uslugi/claude/wersje) jest widoczna, ale nic poza nim.
    _sprawdz_wglad(
        wynik.stdout + wynik.stderr,
        projekt,
        run_dir,
        gniazda,
        settings.claude_profile_dir,
        katalog_cli(settings),
    )


def test_z_piaskownicy_cli_widac_z_uslug_tylko_katalog_wersji_cli(tmp_path: Path) -> None:
    """Z ``/danaco/uslugi`` widać wyłącznie drogę do katalogu wersji CLI, a w nim to, co leży na serwerze.

    Rodzeństwo (inna wersja, skrypty aktualizacji, wtyczki, ``bin``) i pozostałe usługi
    (PostgreSQL, Qdrant, Caddy…) nie istnieją; sam katalog wersji jest tylko do odczytu.
    """
    from nexus.agent.runner import cli_environment, cli_w_piaskownicy, katalog_cli

    settings = Settings(data_dir=tmp_path / "dane", claude_profile_dir=tmp_path / "profil")
    katalog = katalog_cli(settings)
    uslugi = Path("/danaco/uslugi")
    if not katalog.is_relative_to(uslugi) or not katalog.is_dir():
        pytest.skip("CLI nie leży w /danaco/uslugi na tym systemie")
    projekt, run_dir, gniazda = tmp_path / "projekt", tmp_path / "run", tmp_path / "gniazda"
    for dir_ in (settings.claude_profile_dir, projekt, run_dir, gniazda):
        dir_.mkdir(parents=True)
    droga = katalog.relative_to(uslugi).parts
    katalogi = " ".join(str(uslugi.joinpath(*droga[:i])) for i in range(1, len(droga) + 1))
    skrypt = (
        f'for d in /danaco/uslugi {katalogi}; do echo "LS $d: $(ls -A "$d" | tr "\\n" " ")"; done; '
        f'touch "{katalog}/proba-zapisu" 2>/dev/null && echo ZAPIS-W-CLI; echo KONIEC'
    )
    polecenie, srodowisko, _ = cli_w_piaskownicy(
        settings,
        ["/usr/bin/bash", "-c", skrypt],
        cli_environment(settings, run_dir, code=True),
        cwd=projekt,
        run_dir=run_dir,
        katalog_gniazda=gniazda,
        lacze=None,
    )
    wynik = subprocess.run(polecenie, env=srodowisko, capture_output=True, text=True, timeout=60, check=False)
    wyjscie = wynik.stdout + wynik.stderr
    assert "KONIEC" in wyjscie and "ZAPIS-W-CLI" not in wyjscie, wyjscie
    widoczne = {
        wiersz.removeprefix("LS ").partition(": ")[0]: set(wiersz.partition(": ")[2].split())
        for wiersz in wyjscie.splitlines()
        if wiersz.startswith("LS ")
    }
    oczekiwane = {"/danaco/uslugi": {droga[0]}}
    for i in range(1, len(droga)):
        oczekiwane[str(uslugi.joinpath(*droga[:i]))] = {droga[i]}
    oczekiwane[str(katalog)] = {wpis.name for wpis in katalog.iterdir()}
    assert widoczne == oczekiwane, wyjscie


def test_z_terminala_kod_nie_widac_systemu(tmp_path: Path, monkeypatch) -> None:
    """Terminal modułu Kod: polecenie i środowisko z ``_w_piaskownicy``."""
    from nexus.api.modules.kod import _w_piaskownicy

    monkeypatch.setenv(*ZMIENNA_SERWERA)
    settings = Settings(data_dir=tmp_path / "dane", piaskownica_siec="host")
    projekt = tmp_path / "projekt"
    projekt.mkdir()
    polecenie, srodowisko, lacze = _w_piaskownicy(settings, projekt, ["/usr/bin/bash", "-c", SKRYPT_WGLADU])
    assert lacze is None
    wynik = subprocess.run(polecenie, env=srodowisko, capture_output=True, text=True, timeout=60, check=False)
    _sprawdz_wglad(wynik.stdout + wynik.stderr, projekt, settings.work_dir)


def test_z_run_program_nie_widac_systemu(harness, monkeypatch) -> None:  # type: ignore[no-untyped-def]
    """``run_program``: prawdziwe narzędzie, z pośrednikiem sieci jak w rozmowie."""
    from nexus.tools.base import registry

    monkeypatch.setenv(*ZMIENNA_SERWERA)
    narzedzie = registry.get("run_program")
    wynik = narzedzie.handler(
        harness.context(), narzedzie.parse({"polecenie": "bash", "argumenty": ["-c", SKRYPT_WGLADU]})
    )
    _sprawdz_wglad(wynik.data["wyjscie"], harness.settings.data_dir)


def test_passwd_i_hosts_nie_zdradzaja_serwera(tmp_path: Path) -> None:
    """``passwd`` zna tylko bieżące konto, ``hosts`` i nazwa hosta nie zdradzają nazw serwera."""
    import pwd

    wyjscie = w_piaskownicy("cut -d: -f1 /etc/passwd; echo ---; hostname; cat /etc/hosts; id -un", tmp_path)
    konta, _, reszta = wyjscie.partition("---")
    biezace = pwd.getpwuid(os.getuid()).pw_name
    assert set(konta.split()) <= {"root", "nobody", biezace}
    assert biezace in reszta.split(), "bieżące konto ma nazwę (git, java, ssh jej wymagają)"
    assert socket.gethostname() not in reszta.split()


# --- token subskrypcji Claude --------------------------------------------------------------

TOKEN_PROBNY = "sk-ant-oat01-" + "Q" * 12 + "W216ZNACZNIK"
#: Wzorzec znajduje token, ale sam go nie zawiera — inaczej trafiałby we własny wiersz polecenia.
WZORZEC_TOKENU = "Q{12}W216ZNACZNI[K]"


def test_polecenie_agenta_nie_dosiega_tokenu(tmp_path: Path) -> None:
    """Token idzie do CLI potokiem; polecenie Bash agenta nie znajdzie go nigdzie w piaskownicy.

    Zastępca CLI czyta token z deskryptora jak Claude Code, a jego proces potomny (polecenie
    agenta) przeszukuje zmienne i deskryptory wszystkich procesów, wiersze poleceń (także
    ``bwrap`` jako procesu 1) i profil CLI (w środku pusty tmpfs). Twardy limit zrzutu pamięci jest 0,
    a ``ptrace`` rodzica blokuje Yama (``ptrace_scope`` ≥ 1).
    """
    from nexus.agent.runner import cli_environment, cli_w_piaskownicy

    scope = Path("/proc/sys/kernel/yama/ptrace_scope")
    assert scope.is_file() and int(scope.read_text()) >= 1, (
        "kernel.yama.ptrace_scope musi być ≥ 1: inaczej polecenie agenta czyta pamięć procesu CLI"
    )
    settings = Settings(data_dir=tmp_path / "dane", claude_profile_dir=tmp_path / "profil")
    projekt, run_dir, gniazda = tmp_path / "projekt", tmp_path / "run", tmp_path / "gniazda"
    for katalog in (settings.claude_profile_dir, projekt, run_dir, gniazda):
        katalog.mkdir(parents=True)
    (settings.claude_profile_dir / "oauth-token").write_text(TOKEN_PROBNY + "\n", encoding="utf-8")
    profil = settings.claude_profile_dir.resolve()
    agent = (
        f"grep -lE '{WZORZEC_TOKENU}' /proc/[0-9]*/environ /proc/[0-9]*/cmdline 2>/dev/null; "
        "for f in /proc/[0-9]*/fd/*; do "
        f'timeout 1 cat "$f" 2>/dev/null | grep -qaE \'{WZORZEC_TOKENU}\' && echo "FD $f"; done; '
        f"grep -rlE '{WZORZEC_TOKENU}' {profil} {projekt.resolve()} 2>/dev/null; "
        f"env | grep -E '{WZORZEC_TOKENU}'; ulimit -Hc; echo KONIEC-AGENTA"
    )
    zastepca_cli = (
        'token=$(cat <&"$CLAUDE_CODE_OAUTH_TOKEN_FILE_DESCRIPTOR"); '
        f"echo \"$token\" | grep -qE '^sk-ant-oat01-{WZORZEC_TOKENU}$' && echo CLI-MA-TOKEN; "
        f"/usr/bin/bash -c {shlex.quote(agent)}"
    )
    polecenie, srodowisko, potok = cli_w_piaskownicy(
        settings,
        ["/usr/bin/bash", "-c", zastepca_cli],
        cli_environment(settings, run_dir, code=True),
        cwd=projekt,
        run_dir=run_dir,
        katalog_gniazda=gniazda,
        lacze=None,
    )
    assert potok is not None
    try:
        wynik = subprocess.run(
            polecenie,
            env=srodowisko,
            pass_fds=(potok,),
            capture_output=True,
            text=True,
            timeout=60,
            check=False,
        )
    finally:
        os.close(potok)
    assert TOKEN_PROBNY not in " ".join(polecenie) and TOKEN_PROBNY not in str(srodowisko)
    linie = wynik.stdout.split()
    assert linie == ["CLI-MA-TOKEN", "0", "KONIEC-AGENTA"], wynik.stdout + wynik.stderr
    # Plik w profilu zostaje na dysku serwera nietknięty — w piaskownicy profilu po prostu nie ma.
    assert (settings.claude_profile_dir / "oauth-token").read_text(encoding="utf-8").strip() == TOKEN_PROBNY


def test_profil_cli_pokazuje_tylko_sesje_tego_konta(tmp_path: Path, monkeypatch) -> None:
    """Profil CLI jest wspólny dla kont: cudze zapisy rozmów i pliki profilu nie są w zasięgu.

    Konto ma własny katalog konfiguracji CLI (``<profil>/konta/k<id>``) i katalog sesji
    (``CLAUDE_CODE_PROJECT_DIR_NAME``). Polecenie agenta widzi w profilu wyłącznie katalog sesji
    swojego konta i może w nim pisać (tam CLI zapisuje rozmowę, którą następna tura wznawia);
    zapis ląduje na dysku serwera. Rozmowy innego konta i stary wspólny katalog ``projects`` znikają.
    """
    import uuid

    from nexus.agent.runner import cli_environment, cli_w_piaskownicy, katalog_sesji_konta, klucz_konta

    # Profil ze ścieżką względną (domyślna ``dane/claude-profil``) też trafia do tmpfs, nie do projektu.
    monkeypatch.chdir(tmp_path)
    settings = Settings(data_dir=tmp_path / "dane", claude_profile_dir=Path("profil"))
    profil = settings.claude_profile_dir
    moje, obce = uuid.uuid4(), uuid.uuid4()
    projekt, run_dir, gniazda = tmp_path / "projekt", tmp_path / "run", tmp_path / "gniazda"
    for katalog in (
        profil / "projects" / "-stary-wspolny",
        katalog_sesji_konta(profil, obce),
        projekt,
        run_dir,
        gniazda,
    ):
        katalog.mkdir(parents=True)
    (katalog_sesji_konta(profil, obce) / "rozmowa.jsonl").write_text("cudza rozmowa\n", encoding="utf-8")
    (profil / "projects" / "-stary-wspolny" / "rozmowa.jsonl").write_text("stara rozmowa\n", encoding="utf-8")
    (profil / ".claude.json").write_text(
        '{"oauthAccount": {"emailAddress": "wlasciciel@serwer"}}', encoding="utf-8"
    )
    sesje = katalog_sesji_konta(profil.resolve(), moje)
    konfiguracja = profil.resolve() / "konta" / klucz_konta(moje)
    skrypt = (
        f"ls -A {profil.resolve()}; ls -A {profil.resolve()}/konta; "
        f"cat {profil.resolve()}/.claude.json 2>/dev/null; "
        f"echo zapis > {sesje}/nowa.jsonl && echo ZAPISANE; "
        '[ "$CLAUDE_CONFIG_DIR" = "' + str(konfiguracja) + '" ] && echo KONFIGURACJA-KONTA'
    )
    polecenie, srodowisko, _ = cli_w_piaskownicy(
        settings,
        ["/usr/bin/bash", "-c", skrypt],
        cli_environment(settings, run_dir, code=True, wlasciciel=moje),
        cwd=projekt,
        run_dir=run_dir,
        katalog_gniazda=gniazda,
        lacze=None,
    )
    wynik = subprocess.run(polecenie, env=srodowisko, capture_output=True, text=True, timeout=60, check=False)
    assert wynik.stdout.split() == ["konta", klucz_konta(moje), "ZAPISANE", "KONFIGURACJA-KONTA"], (
        wynik.stdout + wynik.stderr
    )
    assert (sesje / "nowa.jsonl").read_text(encoding="utf-8") == "zapis\n"


# --- sekrety łańcucha narzędzi (Z24) ------------------------------------------------------


def _lancuch_z_sekretami(katalog: Path) -> dict[str, str]:
    """Atrapa łańcucha narzędzi: pliki z sekretami i pliki potrzebne programom (ścieżka → treść)."""
    pliki = {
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
    for sciezka, tresc in pliki.items():
        plik = katalog / sciezka
        plik.parent.mkdir(parents=True, exist_ok=True)
        plik.write_text(tresc, encoding="utf-8")
    (katalog / "bin" / "slowa-kluczowe").chmod(0o755)
    # Dowiązanie do sekretu: zasłania się sam plik, a dowiązanie nie psuje startu piaskownicy.
    (katalog / "web" / "sklep" / "program" / "link.env").symlink_to(".env")
    return pliki


def test_piaskownica_maskuje_sekrety_programow(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Pliki z sekretami łańcucha narzędzi są w piaskownicy puste; pliki potrzebne programom — nie.

    ``.env`` wydań wzorcowych, ``gh.env``, dane logowania do rejestru i plik ``credentials.yml``
    znikają z zasięgu agenta. Zostają: ``go.env``, ``tokenizer.json``, ustawienia pnpm w ``.npmrc``,
    reguły semgrep z „secret” w nazwie, program z „klucz” w nazwie, wzór ``.env.example``
    i publiczne szablony z ``zasoby``.
    """
    lancuch, projekt = tmp_path / "programy", tmp_path / "projekt"
    projekt.mkdir()
    pliki = _lancuch_z_sekretami(lancuch)
    monkeypatch.setattr(piaskownica, "TOOLCHAIN", lancuch)
    piaskownica.zapomnij_sekrety()
    try:
        skrypt = "; ".join(f"printf '%s %s\\n' {sciezka} $(wc -c < {lancuch / sciezka})" for sciezka in pliki)
        rozmiary = dict(linia.split() for linia in w_piaskownicy(skrypt, projekt).splitlines())
        zasloniete = {sciezka for sciezka, rozmiar in rozmiary.items() if rozmiar == "0"}
        assert zasloniete == {
            "web/sklep/program/.env",
            "web/sklep/program/config/credentials.yml",
            "web/calcom/program/gh.env",
            "web/prywatny/.npmrc",
        }, rozmiary
        assert set(rozmiary) == set(pliki)
        # Przez dowiązanie też widać pusty plik — i dowiązanie nie przerywa startu piaskownicy.
        assert w_piaskownicy(f"wc -c < {lancuch}/web/sklep/program/link.env", projekt).strip() == "0"

        # Przełącznik wyłącza maskowanie (wyjście awaryjne, gdy wzorzec zabrał plik programowi).
        monkeypatch.setattr(piaskownica, "maskowanie_wlaczone", lambda: False)
        assert w_piaskownicy(f"cat {lancuch}/web/sklep/program/.env", projekt).strip() == "APP_SECRET=tajne"
    finally:
        piaskownica.zapomnij_sekrety()


def test_lista_sekretow_zapamietana_i_odswiezana_w_tle(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Start piaskownicy nie czeka na przeszukiwanie łańcucha: lista żyje kilka minut, potem
    odświeża się w tle, a do tego czasu obowiązuje poprzednia."""
    import time

    lancuch = tmp_path / "programy"
    _lancuch_z_sekretami(lancuch)
    piaskownica.zapomnij_sekrety()
    try:
        pierwsza = piaskownica.pliki_sekretow(lancuch)
        assert lancuch / "web" / "calcom" / "program" / "gh.env" in pierwsza
        nowy = lancuch / "web" / "nowy" / ".env"
        nowy.parent.mkdir(parents=True)
        nowy.write_text("HASLO=x\n", encoding="utf-8")
        assert piaskownica.pliki_sekretow(lancuch) == pierwsza, "świeża lista z pamięci"
        monkeypatch.setattr(piaskownica, "SEKRETY_WAZNOSC_S", 0.0)
        assert piaskownica.pliki_sekretow(lancuch) == pierwsza, "przeterminowana — odświeżenie w tle"
        for _ in range(100):
            if nowy in piaskownica.pliki_sekretow(lancuch):
                break
            time.sleep(0.05)
        assert nowy in piaskownica.pliki_sekretow(lancuch)
    finally:
        piaskownica.zapomnij_sekrety()


def test_pierwsze_przeszukanie_sekretow_raz_dla_rownoleglych_wywolan(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Po starcie workera wiele zadań naraz pyta o listę sekretów: łańcuch przeszukuje się raz,
    a pozostałe wywołania czekają na ten wynik (przegląd P1 — skan idzie w wątku, nie w pętli)."""
    import threading
    import time

    lancuch = tmp_path / "programy"
    przeszukania: list[Path] = []

    def wolne_przeszukanie(korzen: Path) -> tuple[Path, ...]:
        przeszukania.append(korzen)
        time.sleep(0.2)
        return (korzen / "gh.env",)

    monkeypatch.setattr(piaskownica, "_szukaj_sekretow", wolne_przeszukanie)
    # Świeży stan modułu na czas testu (monkeypatch przywraca poprzedni): przy zakleszczeniu sprzątanie
    # nie czeka na blokadę, którą trzyma zawieszony wątek.
    monkeypatch.setattr(piaskownica, "_sekrety", {})
    monkeypatch.setattr(piaskownica, "_sekrety_odswiezane", set())
    monkeypatch.setattr(piaskownica, "_blokada_sekretow", threading.Lock())
    monkeypatch.setattr(piaskownica, "_pierwsze_przeszukanie", threading.Lock())
    wyniki: list[tuple[Path, ...]] = []
    bledy: list[BaseException] = []

    def wywolaj() -> None:
        try:
            wyniki.append(piaskownica.pliki_sekretow(lancuch))
        except BaseException as blad:  # noqa: BLE001 - błąd z wątku ma wyjść w teście, nie zginąć
            bledy.append(blad)

    # Wątki demoniczne: zakleszczenie oblewa test, zamiast zawiesić pytest (bramkę wydań).
    watki = [threading.Thread(target=wywolaj, daemon=True) for _ in range(6)]
    for watek in watki:
        watek.start()
    for watek in watki:
        watek.join(timeout=10)
    assert not any(watek.is_alive() for watek in watki), "zakleszczenie przy pierwszym przeszukaniu"
    assert bledy == []
    assert przeszukania == [lancuch]
    assert wyniki == [(lancuch / "gh.env",)] * 6


def test_blad_przeszukania_nie_zostawia_pustej_listy(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Nieudane przeszukanie zapisywało pustą listę na 10 minut — piaskownica bez żadnej zasłony.
    Teraz błąd wychodzi do wywołującego (polecenie piaskownicy nie powstaje), a lista nie jest zapisana."""
    lancuch = tmp_path / "programy"
    przeszukania: list[int] = []

    def przeszukanie(korzen: Path) -> tuple[Path, ...]:
        przeszukania.append(1)
        if len(przeszukania) == 1:
            raise PermissionError("katalog bez prawa odczytu")
        return (korzen / "a.env",)

    monkeypatch.setattr(piaskownica, "_szukaj_sekretow", przeszukanie)
    piaskownica.zapomnij_sekrety()
    try:
        with pytest.raises(PermissionError):
            piaskownica.pliki_sekretow(lancuch)
        assert piaskownica.pliki_sekretow(lancuch) == (lancuch / "a.env",)
    finally:
        piaskownica.zapomnij_sekrety()


def test_plik_bez_prawa_sprawdzenia_nie_wywraca_przeszukania(tmp_path: Path) -> None:
    """Katalog z prawem odczytu, ale bez prawa przejścia: ``stat`` jego plików zgłasza EACCES. Taki plik
    jest pomijany (konto usługi i tak go nie przeczyta), a reszta łańcucha zostaje przeszukana."""
    import os

    lancuch = tmp_path / "programy"
    _lancuch_z_sekretami(lancuch)
    zamkniety = lancuch / "web" / "zamkniety"
    zamkniety.mkdir()
    (zamkniety / ".env").write_text("HASLO=x\n", encoding="utf-8")
    zamkniety.chmod(0o444)
    try:
        if os.geteuid() == 0:
            pytest.skip("root przechodzi przez każdy katalog")
        lista = piaskownica._szukaj_sekretow(lancuch)
        assert lancuch / "web" / "calcom" / "program" / "gh.env" in lista
    finally:
        zamkniety.chmod(0o755)


def test_przygotowanie_sekretow_nie_zatrzymuje_petli_zdarzen(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Pierwsze przeszukanie w kodzie asynchronicznym (terminal modułu Kod, przebieg CLI) idzie
    w wątku: w tym czasie pętla zdarzeń obsługuje inne zadania (przegląd P1, V3)."""
    import asyncio
    import time

    lancuch = tmp_path / "programy"
    lancuch.mkdir()
    monkeypatch.setattr(piaskownica, "TOOLCHAIN", lancuch)
    monkeypatch.setattr(piaskownica, "maskowanie_wlaczone", lambda: True)

    def wolne(_korzen: Path) -> tuple[Path, ...]:
        time.sleep(0.5)
        return ()

    monkeypatch.setattr(piaskownica, "_szukaj_sekretow", wolne)
    piaskownica.zapomnij_sekrety()

    async def run() -> int:
        takty = 0

        async def serce() -> None:
            nonlocal takty
            while True:
                await asyncio.sleep(0.05)
                takty += 1

        zadanie = asyncio.create_task(serce())
        await piaskownica.przygotuj_sekrety()
        zadanie.cancel()
        return takty

    try:
        assert asyncio.run(run()) >= 5, "pętla zdarzeń stała w czasie przeszukania"
    finally:
        piaskownica.zapomnij_sekrety()


@pytest.mark.skipif(
    not Path("/danaco/programy/kod/go/go/bin/go").is_file(), reason="brak łańcucha narzędzi serwera"
)
def test_programy_lancucha_dzialaja_z_maskowaniem(tmp_path: Path) -> None:
    """Go, Node i Python z łańcucha serwera ruszają w piaskownicy z zasłoniętymi sekretami,
    a plik ``tokenizer.json`` modelu i ``go.env`` zostają czytelne."""
    piaskownica.zapomnij_sekrety()
    tokenizer = next(Path("/danaco/programy/modele").glob("*/tokenizer.json"), None)
    polecenia = [
        "/danaco/programy/kod/go/go/bin/go version",
        "/danaco/programy/kod/node/bin/node --version",
        "/danaco/programy/kod/python/srodowiska/narzedzia/bin/python3 --version",
        "test -s /danaco/programy/kod/go/go/go.env && echo GO-ENV",
    ]
    if tokenizer is not None:
        polecenia.append(f"test -s {tokenizer} && echo TOKENIZER")
    wyjscie = w_piaskownicy(" && ".join(polecenia), tmp_path)
    assert "go version go" in wyjscie and "GO-ENV" in wyjscie, wyjscie
    assert "Python 3" in wyjscie and "\nv" in f"\n{wyjscie}", wyjscie
    if tokenizer is not None:
        assert "TOKENIZER" in wyjscie


# --- zapis programów w piaskownicy (audyt zapisu programów) ----------------------------------


def test_srodowisko_programow_kieruje_zapis_poza_lancuch_narzedzi(tmp_path: Path, monkeypatch) -> None:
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
    monkeypatch.setattr(piaskownica, "SRODOWISKO_SYSTEMU", system)
    dom, pamiec = tmp_path / "dom", tmp_path / "pamiec"

    zmienne = piaskownica.srodowisko_programow(dom, pamiec=pamiec)
    assert zmienne["PATH"] == "/danaco/programy/bin:/usr/bin"
    assert zmienne["CARGO_HOME"] == str(dom / ".cargo")
    assert zmienne["GRADLE_USER_HOME"] == str(pamiec / "gradle")
    assert zmienne["PNPM_CONFIG_STORE_DIR"] == str(pamiec / "pnpm" / "store")
    assert zmienne["npm_config_cache"] == str(pamiec / "npm")
    maven = f"-Dmaven.repo.local={pamiec / 'maven'} -Dmaven.repo.local.tail=/danaco/cache/maven"
    assert zmienne["MAVEN_OPTS"] == maven
    # Wspólne pamięci tylko do odczytu i położenia SDK zostają.
    assert zmienne["GRADLE_RO_DEP_CACHE"] == "/danaco/cache/gradle/caches"
    assert zmienne["JAVA_HOME"] == "/danaco/programy/kod/java/jdk-21"
    assert "STRIPE_API_KEY" not in zmienne
    # Bez pamięci konta (konto próbne) zależności zostają w katalogu uruchomienia.
    bez_pamieci = piaskownica.srodowisko_programow(dom)
    assert bez_pamieci["GRADLE_USER_HOME"].startswith(f"{dom}/")
    assert all(not wartosc.startswith(str(pamiec)) for wartosc in bez_pamieci.values())


def test_pamiec_budow_osobna_dla_konta_i_czyszczona_po_limicie(tmp_path: Path, monkeypatch) -> None:
    jedno, drugie = (piaskownica.pamiec_budow(tmp_path, konto) for konto in ("konto-a", "konto-b"))
    assert jedno != drugie and jedno.parent == drugie.parent
    assert (jedno.stat().st_mode & 0o777) == 0o700
    (jedno / "gradle").mkdir()
    (jedno / "gradle" / "duzy.bin").write_bytes(b"x" * 4096)
    (jedno / "dowiazanie").symlink_to("/usr/bin")  # nie liczone, nie śledzone
    # W limicie albo przed upływem okna sprawdzania — pamięć zostaje.
    monkeypatch.setattr(piaskownica, "PAMIEC_BUDOW_LIMIT_B", 1024)
    assert (piaskownica.pamiec_budow(tmp_path, "konto-a") / "gradle" / "duzy.bin").is_file()
    monkeypatch.setattr(piaskownica, "PAMIEC_BUDOW_SPRAWDZENIE_S", 0.0)
    po_limicie = piaskownica.pamiec_budow(tmp_path, "konto-a")
    assert po_limicie == jedno and po_limicie.is_dir() and not (po_limicie / "gradle").exists()
    assert drugie.is_dir()
    assert Path("/usr/bin").is_dir()


def test_zapis_sdk_przekierowuje_bez_kopii_programu(tmp_path: Path) -> None:
    """Blokada Fluttera (podpięty pusty plik) i warstwy overlay nad wtyczką Gradle Fluttera
    i ``lighthouse/.tmp``: program dopisuje w swoim katalogu, zapis ląduje w katalogu zadania,
    źródła zostają tylko do odczytu, a program w łańcuchu się nie zmienia — bez kopii programu."""
    blokada = piaskownica.ZAPIS_SDK[0][0]
    wtyczka = piaskownica._WTYCZKA_GRADLE
    lighthouse = piaskownica._LIGHTHOUSE_TMP
    if not (blokada.is_file() and wtyczka.is_dir() and lighthouse.is_dir()):
        pytest.skip("brak Fluttera i Lighthouse w łańcuchu narzędzi tej maszyny")
    katalog = tmp_path / "zadanie"
    katalog.mkdir()
    miejsca = piaskownica.zapis_sdk(Path(tempfile.mkdtemp(dir=tmp_path)))
    nakladki = {m.cel: m for m in miejsca if isinstance(m, piaskownica.Nakladka)}
    pliki = [m for m in miejsca if not isinstance(m, piaskownica.Nakladka)]
    assert [cel for _, cel in pliki] == [blokada]
    assert set(nakladki) == {wtyczka, lighthouse}
    # Nic nie jest kopiowane: blokada pusta, warstwy puste.
    assert pliki[0][0].stat().st_size == 0
    assert all(not any(n.gora.iterdir()) and not any(n.praca.iterdir()) for n in nakladki.values())
    przed = sorted(p.name for p in wtyczka.iterdir())
    przed_lh = sorted(p.name for p in lighthouse.iterdir())
    args = piaskownica.polecenie(
        piaskownica.znajdz_bwrap(),
        [
            "/usr/bin/sh",
            "-c",
            f"touch {blokada} && echo BLOKADA; "
            f"mkdir -p {wtyczka}/build/proba {wtyczka}/.gradle && echo WTYCZKA; "
            f"test -f {wtyczka}/settings.gradle.kts && echo SKRYPTY; "
            f"touch {wtyczka}/settings.gradle.kts 2>/dev/null || echo ZRODLA_TYLKO_ODCZYT; "
            f"echo raport > {lighthouse}/raport.json && echo LIGHTHOUSE",
        ],
        cwd=katalog,
        zapis=(katalog,),
        pliki=miejsca,
    )
    assert "--overlay-src" in args
    wynik = subprocess.run(args, capture_output=True, text=True, timeout=60, check=False)
    oczekiwane = ["BLOKADA", "WTYCZKA", "SKRYPTY", "ZRODLA_TYLKO_ODCZYT", "LIGHTHOUSE"]
    assert wynik.stdout.split() == oczekiwane, wynik.stdout + wynik.stderr
    # Program w łańcuchu bez zmian, zapis w górnych warstwach zadania.
    assert sorted(p.name for p in wtyczka.iterdir()) == przed
    assert sorted(p.name for p in lighthouse.iterdir()) == przed_lh
    assert (nakladki[wtyczka].gora / "build" / "proba").is_dir()
    assert (nakladki[lighthouse].gora / "raport.json").read_text() == "raport\n"
    # Katalog roboczy overlay (jądro zakłada w nim ``work`` z prawami 000) też da się usunąć.
    zadanie = next(iter(nakladki.values())).gora.parent.parent
    piaskownica.usun_drzewo(zadanie)
    assert not zadanie.exists()


def test_chrome_gpg_i_pamieci_kont_w_piaskownicy(tmp_path: Path) -> None:
    """Chrome działa z nakładki (bez własnej piaskownicy), gpg-agent ma katalog gniazd,
    a pamięci kont serwera w /danaco/cache są puste."""
    dom = tmp_path / "dom"
    zmienne = piaskownica.nakladka_chrome(dom / ".bin")
    if not zmienne:
        pytest.skip("brak Chrome na tej maszynie")
    assert {zmienne[nazwa] for nazwa in piaskownica.ZMIENNE_CHROME} == {str(dom / ".bin" / "chrome")}
    skrypt = (
        '"$CHROME_PATH" --headless=new --dump-dom "data:text/html,<p>strona-ok</p>" 2>/dev/null; '
        'test -d "/run/user/$(id -u)" && echo GNIAZDA; '
        f"echo KONTA; ls -A {piaskownica.PAMIEC_KONT}"
    )
    args = piaskownica.polecenie(
        piaskownica.znajdz_bwrap(),
        ["/usr/bin/sh", "-c", skrypt],
        cwd=tmp_path,
        zapis=(tmp_path,),
        odczyt=(piaskownica.PAMIEC_SERWERA,),
        srodowisko_procesu=piaskownica.srodowisko({**zmienne, "HOME": str(dom)}),
    )
    wynik = subprocess.run(args, capture_output=True, text=True, timeout=120, check=False)
    assert "strona-ok" in wynik.stdout and "GNIAZDA" in wynik.stdout, wynik.stdout + wynik.stderr
    # Widać najwyżej drogę do katalogu zadania, gdy test biegnie w pamięci konta (TMPDIR serwera).
    droga = (
        {tmp_path.resolve().relative_to(piaskownica.PAMIEC_KONT).parts[0]}
        if tmp_path.resolve().is_relative_to(piaskownica.PAMIEC_KONT)
        else set()
    )
    assert set(wynik.stdout.split("KONTA")[-1].split()) <= droga, "pamięci kont serwera mają być niewidoczne"


def test_java_dostaje_przekaznik_sieci(tmp_path: Path) -> None:
    """Java nie czyta ``HTTPS_PROXY``: Maven dostaje przekaźnik w ``MAVEN_OPTS`` (transport
    ``wagon``), Gradle — w ``gradle.properties``, zakładanym bez podążania za dowiązaniami."""
    from nexus.agent import posrednik_sieci

    lacze = posrednik_sieci.Lacze()
    try:
        args = piaskownica.polecenie(
            piaskownica.znajdz_bwrap(),
            ["/usr/bin/true"],
            cwd=tmp_path,
            zapis=(tmp_path,),
            posrednik=lacze,
            srodowisko_procesu={"PATH": "/usr/bin", "MAVEN_OPTS": "-Dmaven.repo.local=/r"},
        )
    finally:
        lacze.zamknij()
    maven = args[args.index("MAVEN_OPTS") + 1]
    assert maven.startswith("-Dmaven.repo.local=/r ") and "-Dhttps.proxyPort=3128" in maven
    assert "-Dmaven.resolver.transport=wagon" in maven

    gradle = tmp_path / "pamiec" / "gradle"
    piaskownica.ustawienia_gradle(gradle)
    tresc = (gradle / "gradle.properties").read_text(encoding="utf-8")
    assert "systemProp.https.proxyHost=127.0.0.1" in tresc and "systemProp.https.proxyPort=3128" in tresc
    (gradle / "gradle.properties").write_text("org.gradle.jvmargs=-Xmx1g\n", encoding="utf-8")
    piaskownica.ustawienia_gradle(gradle)  # plik użytkownika zostaje
    assert (gradle / "gradle.properties").read_text(encoding="utf-8") == "org.gradle.jvmargs=-Xmx1g\n"
    # Dowiązanie podłożone w miejscu katalogu (albo pliku) nie kieruje zapisu poza pamięć.
    cel = tmp_path / "poza"
    cel.mkdir()
    podlozony = tmp_path / "inna" / "gradle"
    podlozony.parent.mkdir()
    podlozony.symlink_to(cel)
    piaskownica.ustawienia_gradle(podlozony)
    assert not (cel / "gradle.properties").exists()
    (gradle / "gradle.properties").unlink()
    (gradle / "gradle.properties").symlink_to(cel / "plik")
    piaskownica.ustawienia_gradle(gradle)
    assert not (cel / "plik").exists()
