"""Piaskownica procesu CLI: agent widzi wyłącznie przestrzeń użytkownika.

Instrukcja trybu mówiła agentowi, żeby nie wychodził poza katalog projektu, ale to było
ograniczenie „w dobrej wierze” — narzędzia ``Read`` i ``Bash`` przyjmują ścieżki
bezwzględne, więc sesja programistyczna mogła przeczytać kod samego Nexusa, cudze
projekty na serwerze i pliki producenta. Tutaj to samo ograniczenie egzekwuje jądro:
proces CLI startuje w osobnej przestrzeni montowań (``bwrap``), w której po prostu nie ma
czego czytać.

Co widać w środku:

* ``/usr`` tylko do odczytu — biblioteki systemowe;
* z ``/etc`` wyłącznie wykaz ``ETC_DOZWOLONE`` (certyfikaty, kroje, konsolidator, DNS, klucze
  darmowych API w ``/etc/danaco/klucze``) oraz generowane ``passwd``, ``group`` i ``hosts`` —
  konfiguracji serwera i jego usług nie widać;
* ``/danaco/programy`` tylko do odczytu — łańcuch narzędzi (node, python, git, pnpm,
  linters), bez którego moduł Kod nie miałby czym budować ani testować; pliki z sekretami
  w nim (``.env`` wydań wzorcowych, ``gh.env``, dane logowania do rejestrów) są zasłonięte
  pustym plikiem (``pliki_sekretow``);
* katalog projektu użytkownika, profil sesji CLI i katalog roboczy zadania — do zapisu.

Czego nie widać: katalogu z kodem Nexusa, pozostałych projektów na serwerze, katalogu
domowego producenta, kluczy serwera (poza kluczami darmowych API), wydań, kopii i danych innych
kont. Tych ścieżek nie da się odczytać ani wymienić, bo w tej przestrzeni montowań nie istnieją.

Sieci hosta też nie widać: proces dostaje własną, pustą przestrzeń sieciową, więc usługi
na pętli zwrotnej serwera — API, Qdrant, chmura, API Caddy — są poza zasięgiem. Internet idzie
wyłącznie przez pośrednika sieci (``posrednik_sieci.Lacze``), tą samą drogą dla procesu CLI
agenta, terminala modułu Kod i ``run_program``. Sieć hosta (``--share-net``) zostaje wyjściem
awaryjnym dla CLI i terminala (``NEXUS_PIASKOWNICA_SIEC=host``). Polecenia sieciowe w trybie Kod
ograniczają dodatkowo reguły CLI.
"""

from __future__ import annotations

import asyncio
import functools
import grp
import logging
import os
import pwd
import re
import shutil
import subprocess
import tempfile
import threading
import time
from pathlib import Path
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from nexus.agent.posrednik_sieci import Lacze

logger = logging.getLogger(__name__)

# Katalogi systemowe montowane tylko do odczytu. ``/etc`` wchodzi wyłącznie wykazem ``ETC_DOZWOLONE``.
SYSTEM_RO = ("/usr",)
ETC = Path("/etc")
#: Wpisy ``/etc``, bez których programy serwera nie działają — reszta (``caddy``, ``systemd``,
#: ``ssh``, ``sudoers``, ``cron*``, ``postgresql``, ``environment``…) w piaskownicy nie istnieje.
#: Z ``danaco`` wchodzi wyłącznie podkatalog ``klucze``. Wykaz dozwolonych, nie zasłanianych: nowy
#: katalog konfiguracji usługi na serwerze nie wycieka sam z siebie. Nieobecne wpisy są pomijane.
ETC_DOZWOLONE = (
    # Konsolidator i rozwiązywanie nazw.
    "ld.so.cache",
    "ld.so.conf",
    "ld.so.conf.d",
    "nsswitch.conf",
    "host.conf",
    "gai.conf",
    "resolv.conf",
    "protocols",
    "services",
    "rpc",
    "networks",
    "ethertypes",
    # Certyfikaty i TLS (bez ``ssl/private``).
    "ssl/certs",
    "ssl/openssl.cnf",
    "ca-certificates",
    "ca-certificates.conf",
    "gnutls",
    "pki/tls/certs",
    # Kroje, grafika, okna (Xvfb, GTK, Qt, Vulkan).
    "fonts",
    "X11",
    "xdg",
    "gtk-2.0",
    "gtk-3.0",
    "glvnd",
    "vulkan",
    "OpenCL",
    "drirc",
    "vdpau_wrapper.cfg",
    "ImageMagick-6",
    "ImageMagick-7",
    "ghostscript",
    "libreoffice",
    "java-17-openjdk",
    "java-21-openjdk",
    # Maven z pakietu systemowego: ``/usr/share/maven/conf`` i ``bin/m2.conf`` prowadzą tu.
    "maven",
    # Pozostałe pliki czytane przez programy.
    "alternatives",
    "mime.types",
    "magic",
    "magic.mime",
    "xattr.conf",
    "inputrc",
    "terminfo",
    "perl",
    "python3",
    "python3.12",
    "python3.13",
    "python3.14",
    "xml",
    "sgml",
    "dictionaries-common",
    "gitconfig",
    "wgetrc",
    "locale.alias",
    "localtime",
    "timezone",
    "os-release",
    "lsb-release",
    "debian_version",
    "mtab",
    # Klucze darmowych API (pixabay, freesound, smithsonian): programy ``pixabay``, ``freesound``
    # i ``muzea-cc0`` czytają ``/etc/danaco/klucze/<nazwa>``. Decyzja właściciela z 02.10.2026:
    # program w piaskownicy może je odczytać. Tylko ten podkatalog — reszta ``/etc/danaco``
    # (hasła usług, klucze repozytoriów, konfiguracja Caddy) zostaje za progiem.
    "danaco/klucze",
)
PRLIMIT = "/usr/bin/prlimit"
#: Nazwa hosta w piaskownicy: prawdziwa nazwa serwera zostaje za progiem.
NAZWA_HOSTA = "nexus"
# ``/bin``, ``/lib`` itd. są na tym systemie dowiązaniami do ``/usr`` – odtwarzamy je.
SYSTEM_LINKS = (
    ("usr/bin", "/bin"),
    ("usr/sbin", "/sbin"),
    ("usr/lib", "/lib"),
    ("usr/lib64", "/lib64"),
)
# Łańcuch narzędzi serwera: programy, nie dane. Bez tego moduł Kod nie ma czym pracować.
TOOLCHAIN = Path("/danaco/programy")

# --- pliki z sekretami w łańcuchu narzędzi -------------------------------------------------
#
# Łańcuch narzędzi jest montowany w całości, a leżą w nim wydania wzorcowe aplikacji z plikami
# ``.env`` (hasła baz, klucze aplikacji), tokeny (``gh.env``) i dane logowania do rejestrów —
# czytelne dla konta usługi, więc i dla agenta. Każdy taki plik jest w piaskownicy zasłonięty
# pustym zwykłym plikiem (``pusty_plik``). Nie ``/dev/null``: urządzenie podpięte w miejsce pliku
# daje przy odczycie „Permission denied”, a kopia katalogu wydania (``cp -r``) kończy się
# błędem. Wzorce są jawne i wąskie, bo za szeroki zasłoniłby plik
# potrzebny programowi: ``*token*`` trafia w ``tokenizer.json`` modeli, ``*secret*``
# i ``*credential*`` — w kilkadziesiąt reguł semgrep (``secrets/…-secret.yaml``) i biblioteki
# ``credentialStore`` serwera języka Kotlin, ``*klucz*`` — w program ``slowa-kluczowe``
# i tablicę LUT, a większość ``.npmrc`` to ustawienia pnpm (``store-dir``, ``node-linker``),
# które kopie wydań wzorcowych muszą zachować. Katalogi ``zasoby`` (publiczne szablony
# i biblioteki kopiowane do projektów — ich ``.env`` pochodzą z otwartych repozytoriów)
# i ``modele`` (wagi) nie są przeszukiwane.

#: Nazwy plików, które zawsze są danymi logowania.
SEKRETY_NAZWY = frozenset(
    {
        ".git-credentials",
        ".netrc",
        ".pypirc",
        ".htpasswd",
        "credentials.json",
        "credentials.yml",
        "credentials.yaml",
        "client_secret.json",
        "client_secrets.json",
        "secrets.json",
        "secrets.yml",
        "secrets.yaml",
    }
)
#: ``*.env`` i ``.env.*`` są konfiguracją z kluczami — poza konfiguracją samego narzędzia go.
SEKRETY_ENV_WYJATKI = frozenset({"go.env"})
#: Wzory konfiguracji bez wartości (kopiowane do projektów na start) zostają widoczne.
SEKRETY_WZORY = (".example", ".sample", ".template", ".dist", ".schema")
#: ``.npmrc`` zasłaniany tylko z danymi logowania do rejestru.
NPMRC_LOGOWANIE = re.compile(r"_auth(?:token)?\s*=|_password\s*=|:username\s*=", re.IGNORECASE)
#: Przeszukiwanie łańcucha: głębokość katalogów, katalogi pomijane i ważność wyniku. Limitu czasu nie ma:
#: przeszukanie urwane w połowie zostawiałoby pliki z sekretami bez zasłony (pomiar: ok. 0,3 s).
SEKRETY_GLEBOKOSC = 6
SEKRETY_POMIJANE = frozenset({"node_modules", ".git", "__pycache__", "site-packages", "dist-packages"})
#: Katalogi pierwszego poziomu łańcucha bez sekretów do zasłonięcia (patrz wyżej).
SEKRETY_POMIJANE_KORZEN = frozenset({"zasoby", "modele"})
SEKRETY_WAZNOSC_S = 600.0
# Katalog z konfiguracją DNS systemd-resolved (``/etc/resolv.conf`` prowadzi do niego).
DNS_RUNTIME = Path("/run/systemd/resolve")

#: Zmienne środowiska, które wolno wpuścić do piaskownicy.
#:
#: ``bwrap`` bez ``--clearenv`` dziedziczy całe środowisko procesu roboczego, a w nim stoją
#: adres bazy, ścieżki do plików z kluczami Stripe i hasłem chmury oraz adresy usług
#: wewnętrznych. Program uruchomiony w piaskownicy (``python``, ``node``, ``make``) czyta
#: je jednym wywołaniem — to wyciek, choć samych plików z sekretami i tak nie widać.
#: Dlatego środowisko jest budowane od zera: tylko to, bez czego programy nie ruszą.
ZMIENNE_DOZWOLONE = (
    "PATH",
    "HOME",
    "LANG",
    "LC_ALL",
    "TERM",
    "TMPDIR",
    "TZ",
    "USER",
    "LOGNAME",
)


def srodowisko(dodatkowe: dict[str, str] | None = None, *, dom: str = "") -> dict[str, str]:
    """Środowisko procesu w piaskownicy: wykaz dozwolonych zmiennych plus to, co podano.

    Buduje od zera, a nie odejmuje od ``os.environ`` — wykaz odejmowany trzeba by
    uzupełniać przy każdej nowej zmiennej, a zapomnienie kończy się wyciekiem.
    """
    czyste = {nazwa: os.environ[nazwa] for nazwa in ZMIENNE_DOZWOLONE if nazwa in os.environ}
    czyste.setdefault("PATH", "/danaco/programy/bin:/usr/local/bin:/usr/bin:/bin")
    if dom:
        czyste["HOME"] = dom
        czyste["TMPDIR"] = dom
    return {**czyste, **(dodatkowe or {})}


def srodowisko_bwrap() -> dict[str, str]:
    """Środowisko samego procesu ``bwrap``.

    ``--clearenv`` czyści środowisko programu, ale nie procesu ``bwrap``, który w piaskownicy
    jest procesem 1: jego ``/proc/1/environ`` czyta każde polecenie agenta. Proces roboczy
    przekazywał tu całe swoje środowisko (adres bazy, ścieżki do kluczy, token CLI).
    """
    return {"PATH": "/usr/bin:/bin"}


def znajdz_bwrap() -> str:
    """Ścieżka do ``bwrap`` albo pusty napis, gdy program nie jest zainstalowany."""
    return shutil.which("bwrap") or ""


@functools.cache
def dostepna() -> bool:
    """Czy piaskownica działa na tym systemie (``bwrap`` uruchamia proces testowy)."""
    program = znajdz_bwrap()
    if not program:
        return False
    try:
        # Bez ``--share-net``, jak domyślna piaskownica: sprawdzenie obejmuje własną przestrzeń sieciową.
        sprawdzenie = [program, "--unshare-all", "--ro-bind", "/usr", "/usr"]
        for cel, dowiazanie in SYSTEM_LINKS:
            if Path(dowiazanie).is_symlink():
                sprawdzenie += ["--symlink", cel, dowiazanie]
        wynik = subprocess.run(  # noqa: S603 - stała lista argumentów
            [*sprawdzenie, "--", "/usr/bin/true"],
            capture_output=True,
            timeout=20,
            check=False,
        )
    except (OSError, subprocess.SubprocessError):
        return False
    if wynik.returncode != 0:
        logger.warning("bwrap nie działa na tym systemie: %s", wynik.stderr.decode("utf-8", "replace")[:200])
    return wynik.returncode == 0


def _npmrc_z_logowaniem(sciezka: Path) -> bool:
    try:
        tresc = sciezka.read_bytes()[:65_536].decode("utf-8", "replace")
    except OSError:
        # Plik, którego konto usługi nie przeczyta, i tak jest dla agenta pusty.
        return True
    return bool(NPMRC_LOGOWANIE.search(tresc))


def _sekret_po_nazwie(nazwa: str) -> bool | None:
    """Rozstrzygnięcie po samej nazwie pliku; ``None`` — o ``.npmrc`` rozstrzyga treść."""
    nazwa = nazwa.lower()
    if nazwa in SEKRETY_NAZWY:
        return True
    if nazwa.endswith(SEKRETY_WZORY):
        return False
    if (nazwa.endswith(".env") and nazwa not in SEKRETY_ENV_WYJATKI) or nazwa.startswith(".env."):
        return True
    return None if nazwa == ".npmrc" else False


def plik_sekretu(sciezka: Path) -> bool:
    """Czy plik łańcucha narzędzi jest sekretem do zasłonięcia (wzorce wyżej)."""
    po_nazwie = _sekret_po_nazwie(sciezka.name)
    return _npmrc_z_logowaniem(sciezka) if po_nazwie is None else po_nazwie


def _szukaj_sekretow(korzen: Path) -> tuple[Path, ...]:
    """Zwykłe pliki z sekretami w łańcuchu (bez dowiązań), z limitem głębokości.

    Nazwę sprawdza przed wywołaniami systemowymi: kandydatów jest kilkadziesiąt na ponad sto tysięcy
    plików, a ``stat`` każdego pliku na zimnej pamięci dysku był głównym kosztem przeszukania.
    """
    start = time.monotonic()
    znalezione: list[Path] = []
    for katalog, podkatalogi, pliki in os.walk(korzen):
        miejsce = Path(katalog)
        glebokosc = len(miejsce.relative_to(korzen).parts)
        pomijane = SEKRETY_POMIJANE | SEKRETY_POMIJANE_KORZEN if glebokosc == 0 else SEKRETY_POMIJANE
        podkatalogi[:] = (
            [] if glebokosc >= SEKRETY_GLEBOKOSC else [n for n in podkatalogi if n not in pomijane]
        )
        for nazwa in pliki:
            if _sekret_po_nazwie(nazwa) is False:
                continue
            sciezka = miejsce / nazwa
            try:
                if not sciezka.is_symlink() and sciezka.is_file() and plik_sekretu(sciezka):
                    znalezione.append(sciezka)
            except OSError:
                # Pliku, którego konto usługi nie sprawdzi (katalog bez prawa przejścia), nie przeczyta
                # ono też w piaskownicy — jeden taki plik nie może wywrócić całego przeszukania.
                continue
    logger.info(
        "Piaskownica: %d plików z sekretami w %s zasłoniętych (przeszukanie %.1f s).",
        len(znalezione),
        korzen,
        time.monotonic() - start,
    )
    return tuple(sorted(znalezione))


_sekrety: dict[Path, tuple[float, tuple[Path, ...]]] = {}
_sekrety_odswiezane: set[Path] = set()
_blokada_sekretow = threading.Lock()
#: Lista sekretów łańcucha przekazana przez workera serwerowi MCP (nowy proces na każde połączenie
#: CLI) — bez niej pierwsze ``run_program`` każdej sesji przeszukiwałoby łańcuch od nowa. Zmienna,
#: a nie plik: katalogi zadania są w piaskownicy CLI do zapisu.
ZMIENNA_SEKRETOW = "NEXUS_SEKRETY_LANCUCHA"
#: Pierwsze przeszukanie łańcucha idzie raz: równoległe wywołania czekają na jego wynik.
_pierwsze_przeszukanie = threading.Lock()


def _odswiez_sekrety(korzen: Path) -> tuple[Path, ...]:
    """Przeszukanie i zapis listy. Błąd przeszukania nie zapisuje niczego (dawniej pusta lista na
    ``SEKRETY_WAZNOSC_S`` — piaskownica bez zasłon): pierwsze wywołanie zgłasza go dalej, więc
    polecenie piaskownicy nie powstaje, a odświeżenie w tle zostawia poprzednią, pełną listę."""
    try:
        lista = _szukaj_sekretow(korzen)
    except BaseException:
        with _blokada_sekretow:
            _sekrety_odswiezane.discard(korzen)
        logger.exception("Piaskownica: nie udało się przeszukać %s — lista sekretów bez zmian.", korzen)
        raise
    with _blokada_sekretow:
        _sekrety[korzen] = (time.monotonic(), lista)
        _sekrety_odswiezane.discard(korzen)
    return lista


def pliki_sekretow(korzen: Path | None = None) -> tuple[Path, ...]:
    """Pliki z sekretami w łańcuchu narzędzi do zasłonięcia w piaskownicy.

    Pierwsze wywołanie w procesie przeszukuje łańcuch (pomiar: ok. 0,3 s na ciepłej pamięci dysku);
    równoległe pierwsze wywołania czekają na to jedno przeszukanie. Kod asynchroniczny przygotowuje
    listę przez ``przygotuj_sekrety`` (w wątku), a procesy rozgrzewają ją przy starcie
    (``przygotuj``). Potem lista żyje ``SEKRETY_WAZNOSC_S`` i odświeża się w tle, a do tego czasu
    obowiązuje poprzednia — uruchomienie programu nie czeka na przeszukiwanie. Plik usunięty
    w międzyczasie wypada z listy (``polecenie`` zasłania wyłącznie istniejące).
    """
    korzen = korzen or TOOLCHAIN
    with _blokada_sekretow:
        przekazana = os.environ.get(ZMIENNA_SEKRETOW)
        if korzen == TOOLCHAIN and korzen not in _sekrety and przekazana is not None:
            _sekrety[korzen] = (
                time.monotonic(),
                tuple(Path(sciezka) for sciezka in przekazana.split(os.pathsep) if sciezka),
            )
        zapis = _sekrety.get(korzen)
        swiezy = zapis is not None and time.monotonic() - zapis[0] < SEKRETY_WAZNOSC_S
        w_tle = zapis is not None and not swiezy and korzen not in _sekrety_odswiezane
        if w_tle:
            _sekrety_odswiezane.add(korzen)
    if zapis is None:
        with _pierwsze_przeszukanie:
            with _blokada_sekretow:
                zapis = _sekrety.get(korzen)
            if zapis is None:
                return _odswiez_sekrety(korzen)
        return zapis[1]
    if w_tle:
        watek = threading.Thread(
            target=_odswiez_sekrety, args=(korzen,), name="sekrety-piaskownicy", daemon=True
        )
        watek.start()
    return zapis[1]


def sekrety_dla_procesu_mcp() -> dict[str, str]:
    """Zmienna z listą sekretów łańcucha dla serwera MCP — tylko gdy lista jest pełna i świeża."""
    with _blokada_sekretow:
        zapis = _sekrety.get(TOOLCHAIN)
    if zapis is None or time.monotonic() - zapis[0] >= SEKRETY_WAZNOSC_S:
        return {}
    return {ZMIENNA_SEKRETOW: os.pathsep.join(str(sciezka) for sciezka in zapis[1])}


def zapomnij_sekrety() -> None:
    """Czyści zapamiętaną listę (następne wywołanie przeszuka łańcuch od nowa)."""
    with _blokada_sekretow:
        _sekrety.clear()
        _sekrety_odswiezane.clear()


def maskowanie_wlaczone() -> bool:
    """Przełącznik ``NEXUS_PIASKOWNICA_MASKUJ_SEKRETY`` (domyślnie włączony; D10)."""
    from nexus.config import get_settings

    return get_settings().piaskownica_maskuj_sekrety


def przygotuj() -> None:
    """Rozgrzewka przy starcie procesu (w wątku): sprawdzenie ``bwrap`` i lista sekretów łańcucha.

    Oba kroki są leniwe i synchroniczne — bez rozgrzewki pierwsze polecenie piaskownicy po starcie
    API albo workera wykonałoby je w pętli zdarzeń i zatrzymało wszystkie żądania procesu.
    """
    if not dostepna():
        return
    if TOOLCHAIN.is_dir() and maskowanie_wlaczone():
        pliki_sekretow(TOOLCHAIN)


async def przygotuj_sekrety() -> None:
    """Lista sekretów gotowa, zanim kod asynchroniczny zbuduje polecenie piaskownicy.

    Pierwsze przeszukanie idzie w wątku; gotowa lista (także przeterminowana, którą odświeża wątek
    w tle) nie kosztuje skoku do wątku.
    """
    if not (TOOLCHAIN.is_dir() and maskowanie_wlaczone()):
        return
    with _blokada_sekretow:
        gotowa = TOOLCHAIN in _sekrety
    if not gotowa:
        await asyncio.to_thread(pliki_sekretow, TOOLCHAIN)


def pusty_plik() -> Path:
    """Pusty plik tylko do odczytu, którym piaskownica zasłania pliki z sekretami."""
    plik = katalog_etc() / "pusty"
    if not plik.is_file() or plik.stat().st_size:
        plik.unlink(missing_ok=True)
        plik.write_bytes(b"")
        plik.chmod(0o444)
    return plik


def _katalogi_zapisu(zapis: tuple[Path, ...]) -> list[Path]:
    """Katalogi do zapisu bez powtórzeń i bez ścieżek zawartych w innych."""
    unikalne: list[Path] = []
    for katalog in sorted({sciezka.resolve() for sciezka in zapis if sciezka}, key=lambda p: len(p.parts)):
        if any(katalog.is_relative_to(wyzej) for wyzej in unikalne):
            continue
        unikalne.append(katalog)
    return unikalne


def _tresci_etc() -> dict[str, str]:
    """``passwd``, ``group`` i ``hosts`` piaskownicy: tylko bieżące konto, bez kont i nazw serwera.

    Katalog domowy w ``passwd`` to ``/tmp`` — Java bierze ``user.home`` z ``getpwuid``, a nie
    z ``HOME``, a ``/tmp`` w piaskownicy jest zapisywalny.
    """
    uid, gid = os.getuid(), os.getgid()
    try:
        konto = pwd.getpwuid(uid).pw_name
    except KeyError:
        konto = "agent"
    try:
        grupa = grp.getgrgid(gid).gr_name
    except KeyError:
        grupa = konto
    passwd = ["root:x:0:0:root:/root:/usr/sbin/nologin"]
    if uid not in (0, 65534):
        passwd.append(f"{konto}:x:{uid}:{gid}::/tmp:/bin/bash")
    passwd.append("nobody:x:65534:65534:nobody:/nonexistent:/usr/sbin/nologin")
    group = ["root:x:0:"]
    if gid not in (0, 65534):
        group.append(f"{grupa}:x:{gid}:")
    group.append("nogroup:x:65534:")
    hosts = f"127.0.0.1\tlocalhost {NAZWA_HOSTA}\n::1\tlocalhost ip6-localhost ip6-loopback\n"
    return {"passwd": "\n".join(passwd) + "\n", "group": "\n".join(group) + "\n", "hosts": hosts}


_katalog_etc: Path | None = None
_blokada_etc = threading.Lock()


def katalog_etc() -> Path:
    """Katalog z plikami ``/etc`` generowanymi dla piaskownicy, zakładany raz na proces.

    Znika po sprzątaniu katalogu tymczasowego, a proces roboczy żyje tygodniami — wtedy
    powstaje od nowa, zamiast psuć każde uruchomienie błędem ``bwrap`` o braku źródła.
    """
    global _katalog_etc
    with _blokada_etc:
        tresci = _tresci_etc()
        katalog = _katalog_etc
        if katalog is None or any(
            not (katalog / nazwa).is_file() or (katalog / nazwa).read_text(encoding="utf-8") != tresc
            for nazwa, tresc in tresci.items()
        ):
            katalog = Path(tempfile.mkdtemp(prefix="nexus-etc-"))
            for nazwa, tresc in tresci.items():
                (katalog / nazwa).write_text(tresc, encoding="utf-8")
            _katalog_etc = katalog
        return katalog


def _montowania_etc() -> list[str]:
    """Argumenty ``bwrap`` składające ``/etc`` z wykazu dozwolonych i plików generowanych."""
    args = ["--dir", str(ETC)]
    for wpis in ETC_DOZWOLONE:
        sciezka = ETC / wpis
        if sciezka.is_symlink():
            # Dowiązanie zostaje dowiązaniem (``resolv.conf`` prowadzi do ``/run/systemd/resolve``).
            args += ["--symlink", os.readlink(sciezka), str(sciezka)]
        elif sciezka.exists():
            args += ["--ro-bind", str(sciezka), str(sciezka)]
    generowane = katalog_etc()
    for nazwa in _tresci_etc():
        args += ["--ro-bind", str(generowane / nazwa), str(ETC / nazwa)]
    return args


def polecenie(
    program: str,
    polecenie_cli: list[str],
    *,
    cwd: Path,
    zapis: tuple[Path, ...],
    odczyt: tuple[Path, ...] = (),
    siec: bool = False,
    posrednik: Lacze | None = None,
    srodowisko_procesu: dict[str, str] | None = None,
    pliki: tuple[tuple[Path, Path], ...] = (),
    katalogi_tylko_odczyt: tuple[tuple[Path, Path], ...] = (),
    puste: tuple[Path, ...] = (),
) -> list[str]:
    """Owija polecenie CLI w ``bwrap``.

    ``zapis`` to katalogi, w których agent ma pracować (projekt, profil sesji, katalog
    roboczy zadania); ``odczyt`` to dodatkowe katalogi tylko do odczytu; ``siec`` wpuszcza
    proces do sieci hosta — wyłącznie wyjście awaryjne, domyślnie przestrzeń sieciowa jest
    pusta; ``posrednik`` (``posrednik_sieci.Lacze``) daje internet przez pośrednika: katalog
    łącza do zapisu, zmienne ``HTTP(S)_PROXY`` i start przekaźnika przed poleceniem — nie łączy
    się z ``siec``; ``srodowisko_procesu`` to komplet zmiennych widocznych w środku — bez niego
    wchodzi sam wykaz z ``srodowisko()``; ``pliki`` to pary (plik zapisywalny, ścieżka w środku)
    dla programu, który musi pisać jeden plik w swoim katalogu tylko do odczytu (blokada
    Fluttera w ``bin/cache``) — cel musi istnieć; ``katalogi_tylko_odczyt`` to pary (katalog,
    punkt montowania w środku) — projekt modułu Kod widziany w katalogu roboczym ``run_program``,
    bez prawa zapisu (punkt montowania musi istnieć). Pozostałe katalogi pojawiają
    się w piaskownicy pod tymi samymi ścieżkami, więc ani polecenie CLI, ani konfiguracja
    MCP nie wymagają tłumaczenia ścieżek. ``puste`` to katalogi widoczne w środku jako pusty,
    zapisywalny ``tmpfs`` — przed katalogami zapisu, więc katalog zapisu wewnątrz nich zostaje
    (profil CLI: zapisy sesji tylko tego projektu, bez tokenu i cudzych rozmów).

    Całe drzewo procesów ma twardy limit zrzutu pamięci 0: ``core_pattern`` serwera to ``core``,
    więc zrzut procesu CLI wylądowałby w katalogu projektu razem z tokenem z jego pamięci,
    a miękki limit polecenie agenta podniesie sobie przez ``prlimit --pid``.
    """
    if siec and posrednik is not None:
        # Przekaźnik w sieci hosta zająłby port pętli zwrotnej serwera i niczego by nie chronił.
        raise ValueError("Sieć hosta i pośrednik sieci wykluczają się.")
    args = [
        program,
        "--unshare-all",
        # Środowisko procesu roboczego zostaje za progiem: ``--clearenv`` odcina wszystko,
        # a do środka wchodzi wyłącznie to, co poda ``srodowisko_procesu``.
        "--clearenv",
        # Proces ginie razem z serwerem – po awarii nie zostaje osierocona sesja CLI.
        "--die-with-parent",
        "--proc",
        "/proc",
        "--dev",
        "/dev",
        "--tmpfs",
        "/tmp",
        "--tmpfs",
        "/run",
    ]
    # Domyślnie własna przestrzeń sieciowa bez łącza: pętla zwrotna serwera jest poza zasięgiem,
    # a internet daje wyłącznie ``posrednik``. Sieć hosta tylko jako wyjście awaryjne.
    if siec:
        args.insert(2, "--share-net")
    # ``/etc/resolv.conf`` jest tu dowiązaniem do ``/run/systemd/resolve``; bez tego katalogu
    # w piaskownicy nie działa rozwiązywanie nazw, czyli nie działa ani silnik, ani sieć narzędzi.
    if DNS_RUNTIME.is_dir():
        args += ["--ro-bind", str(DNS_RUNTIME), str(DNS_RUNTIME)]
    for katalog in SYSTEM_RO:
        if Path(katalog).is_dir():
            args += ["--ro-bind", katalog, katalog]
    args += _montowania_etc()
    args += ["--hostname", NAZWA_HOSTA]
    for cel, dowiazanie in SYSTEM_LINKS:
        if Path(dowiazanie).is_symlink():
            args += ["--symlink", cel, dowiazanie]
    if TOOLCHAIN.is_dir():
        args += ["--ro-bind", str(TOOLCHAIN), str(TOOLCHAIN)]
        if maskowanie_wlaczone():
            # Po montażu łańcucha: pusty plik przykrywa plik z sekretem pod tą samą ścieżką.
            pusty = str(pusty_plik())
            for plik in pliki_sekretow(TOOLCHAIN):
                if plik.is_file() and not plik.is_symlink():
                    args += ["--ro-bind", pusty, str(plik)]
    for katalog in odczyt:
        if katalog and katalog.is_dir():
            pelna = katalog.resolve()
            args += ["--ro-bind", str(pelna), str(pelna)]
    for katalog in puste:
        args += ["--tmpfs", str(katalog.resolve())]
    for katalog in _katalogi_zapisu((*zapis, posrednik.katalog) if posrednik is not None else zapis):
        args += ["--bind", str(katalog), str(katalog)]
    # Po montowaniach tylko do odczytu: podpięcie pliku przykrywa jego odpowiednik z łańcucha.
    for zrodlo, cel in pliki:
        if zrodlo.is_file() and cel.exists():
            args += ["--bind", str(zrodlo.resolve()), str(cel)]
    # Po katalogach zapisu: katalog tylko do odczytu przykrywa pusty punkt montowania w nich.
    for zrodlo, cel in katalogi_tylko_odczyt:
        if zrodlo.is_dir() and cel.is_dir():
            args += ["--ro-bind", str(zrodlo.resolve()), str(cel)]
    # Ścieżki muszą być bezwzględne: w piaskownicy nie ma katalogu bieżącego procesu
    # roboczego, więc ścieżka względna wskazywałaby tam, gdzie nic nie zamontowano.
    zmienne = dict(srodowisko_procesu or srodowisko())
    if posrednik is not None:
        # Adres przekaźnika wygrywa z tym, co przyszło z serwera — innego pośrednika w pustej
        # przestrzeni sieciowej i tak nie widać.
        zmienne.update(posrednik.zmienne)
        polecenie_cli = posrednik.polecenie(polecenie_cli)
    for nazwa, wartosc in zmienne.items():
        args += ["--setenv", nazwa, wartosc]
    args += ["--chdir", str(cwd.resolve()), "--"]
    if Path(PRLIMIT).is_file():
        args += [PRLIMIT, "--core=0:0", "--"]
    return [*args, *polecenie_cli]
