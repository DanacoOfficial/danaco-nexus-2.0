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
awaryjnym dla CLI i terminala (``NEXUS_SANDBOX_NETWORK=host``). Polecenia sieciowe w trybie Kod
ograniczają dodatkowo reguły CLI.
"""

from __future__ import annotations

import asyncio
import contextlib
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
from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING

from nexus_agent.programs.paths import program_path

if TYPE_CHECKING:
    from nexus_agent.sandbox.network_proxy import Join

logger = logging.getLogger(__name__)

# Katalogi systemowe montowane tylko do odczytu. ``/etc`` wchodzi wyłącznie wykazem ``ETC_DOZWOLONE``.
SYSTEM_RO = ("/usr",)
ETC = Path("/etc")
#: Wpisy ``/etc``, bez których programy serwera nie działają — reszta (``caddy``, ``systemd``,
#: ``ssh``, ``sudoers``, ``cron*``, ``postgresql``, ``environment``…) w piaskownicy nie istnieje.
#: Z ``danaco`` wchodzi wyłącznie podkatalog ``klucze``. Wykaz dozwolonych, nie zasłanianych: nowy
#: katalog konfiguracji usługi na serwerze nie wycieka sam z siebie. Nieobecne wpisy są pomijane.
ALLOWED_ETC_PATHS = (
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
    # i ``muzea-cc0`` czytają ``/etc/danaco/klucze/<nazwa>``. Decyzja właściciela:
    # program w piaskownicy może je odczytać. Tylko ten podkatalog — reszta ``/etc/danaco``
    # (hasła usług, klucze repozytoriów, konfiguracja Caddy) zostaje za progiem.
    "danaco/klucze",
)
PRLIMIT = "/usr/bin/prlimit"
#: Nazwa hosta w piaskownicy: prawdziwa nazwa serwera zostaje za progiem.
HOST_NAME = "nexus"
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
SECRET_NAMES = frozenset(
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
SECRETS_ENV_EXCEPTIONS = frozenset({"go.env"})
#: Wzory konfiguracji bez wartości (kopiowane do projektów na start) zostają widoczne.
SECRETS_PATTERNS = (".example", ".sample", ".template", ".dist", ".schema")
#: ``.npmrc`` zasłaniany tylko z danymi logowania do rejestru.
LOGIN_NPMRC = re.compile(r"_auth(?:token)?\s*=|_password\s*=|:username\s*=", re.IGNORECASE)
#: Przeszukiwanie łańcucha: głębokość katalogów, katalogi pomijane i ważność wyniku. Limitu czasu nie ma:
#: przeszukanie urwane w połowie zostawiałoby pliki z sekretami bez zasłony (pomiar: ok. 0,3 s).
SECRETS_DEPTH = 6
SECRETS_SKIPPED = frozenset({"node_modules", ".git", "__pycache__", "site-packages", "dist-packages"})
#: Katalogi pierwszego poziomu łańcucha bez sekretów do zasłonięcia (patrz wyżej).
SECRETS_SKIPPED_ROOT = frozenset({"zasoby", "modele"})
SECRETS_VALIDITY_S = 600.0
# Katalog z konfiguracją DNS systemd-resolved (``/etc/resolv.conf`` prowadzi do niego).
DNS_RUNTIME = Path("/run/systemd/resolve")

#: Zmienne środowiska, które wolno wpuścić do piaskownicy.
#:
#: ``bwrap`` bez ``--clearenv`` dziedziczy całe środowisko procesu roboczego, a w nim stoją
#: adres bazy, ścieżki do plików z kluczami Stripe i hasłem chmury oraz adresy usług
#: wewnętrznych. Program uruchomiony w piaskownicy (``python``, ``node``, ``make``) czyta
#: je jednym wywołaniem — to wyciek, choć samych plików z sekretami i tak nie widać.
#: Dlatego środowisko jest budowane od zera: tylko to, bez czego programy nie ruszą.
ALLOWED_ENV_VARS = (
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


def srodowisko(extra: dict[str, str] | None = None, *, home: str = "") -> dict[str, str]:
    """Środowisko procesu w piaskownicy: wykaz dozwolonych zmiennych plus to, co podano.

    Buduje od zera, a nie odejmuje od ``os.environ`` — wykaz odejmowany trzeba by
    uzupełniać przy każdej nowej zmiennej, a zapomnienie kończy się wyciekiem.
    """
    clean = {name: os.environ[name] for name in ALLOWED_ENV_VARS if name in os.environ}
    clean.setdefault("PATH", "/danaco/programy/bin:/usr/local/bin:/usr/bin:/bin")
    if home:
        clean["HOME"] = home
        clean["TMPDIR"] = home
    return {**clean, **(extra or {})}


# --- środowisko programów serwera ----------------------------------------------------------
#
# Programy łańcucha narzędzi biorą położenia SDK i pamięci podręcznych z ``/etc/environment``
# (pełny PATH, Rust, Java, Go, Android, modele). W piaskownicy ``/danaco/programy`` i ``/danaco/cache``
# są tylko do odczytu, więc każda zmienna wskazująca katalog, do którego program pisze, dostaje
# katalog zapisu uruchomienia. Inaczej ``pnpm add`` kończył się „Failed to write cafs … Read-only
# file system”, a ``mvn`` i ``npm`` błędem ``EROFS`` (audyt zapisu programów, N1).

#: Środowisko systemu: pełny PATH i położenia SDK (Rust, Java, Go, przeglądarki, modele).
SYSTEM_ENVIRONMENT = Path("/etc/environment")
#: Zmienne ``/etc/environment`` wskazujące katalogi, do których program pisze → podkatalog
#: katalogu domowego uruchomienia. Podmieniane tylko wtedy, gdy ``/etc/environment`` je ustawia.
TO_WRITE = {
    "CARGO_HOME": ".cargo",
    "UV_CACHE_DIR": ".cache/uv",
    "BUN_INSTALL": ".bun",
    "BUN_INSTALL_CACHE_DIR": ".bun/install/cache",
    "BUN_RUNTIME_TRANSPILER_CACHE_PATH": ".bun/transpiler",
    "DENO_DIR": ".cache/deno",
    "DENO_INSTALL_ROOT": ".deno",
    "PUB_CACHE": ".pub-cache",
}
#: Zależności budów → podkatalog pamięci budów (``srodowisko_programow(pamiec=…)``), a bez niej
#: katalogu domowego. Ustawiane zawsze: bez zmiennej nakładka podstawia katalog wspólny, w
#: piaskownicy tylko do odczytu (``zasoby/pnpm/store``, ``/danaco/cache/npm``, ``/danaco/cache/gradle``).
BUILD_DEPENDENCIES = {
    "GRADLE_USER_HOME": "gradle",
    "PNPM_CONFIG_STORE_DIR": "pnpm/store",
    "PNPM_CONFIG_CACHE_DIR": "pnpm/cache",
    "npm_config_cache": "npm",
}
#: Wspólne pamięci serwera (modele, moduły Go, zależności Gradle i Mavena): w piaskownicy tylko do odczytu.
SERVER_MEMORY = Path("/danaco/cache")
#: Pamięci kont serwera (``admin``, ``agent``, ``danaco-nexus``) w ``PAMIEC_SERWERA``: w piaskownicy
#: zawsze pusty ``tmpfs``. Katalog konta usługi jest czytelny dla procesu w piaskownicy, a zbierałby
#: pliki programów uruchamianych dla wszystkich klientów poza piaskownicą.
ACCOUNT_MEMORY = SERVER_MEMORY / "konta"
#: Wspólne repozytorium Mavena: ogon tylko do odczytu (``maven.repo.local.tail``, Maven 3.9) —
#: zależność, która tam jest, nie jest pobierana drugi raz; nowa trafia do repozytorium prywatnego.
MAVEN_TAIL = SERVER_MEMORY / "maven"
#: Pamięci bibliotek (numba w librosie, matplotlib) — zawsze u siebie.
LIBRARY_MEMORY = {"NUMBA_CACHE_DIR": ".cache/numba", "MPLCONFIGDIR": ".cache/matplotlib"}


def system_environment() -> dict[str, str]:
    """Zmienne z ``/etc/environment`` bez niczego, co wygląda na sekret."""
    variables: dict[str, str] = {}
    try:
        rows = SYSTEM_ENVIRONMENT.read_text(encoding="utf-8").splitlines()
    except OSError:
        return variables
    for row in rows:
        name, char, value = row.strip().removeprefix("export ").partition("=")
        name = name.strip()
        if not char or not re.fullmatch(r"[A-Z_][A-Z0-9_]*", name):
            continue
        if re.search(r"TOKEN|KEY|SECRET|PASS", name):
            continue
        variables[name] = value.strip().strip("\"'")
    return variables


def program_environment(home: Path, *, memory: Path | None = None) -> dict[str, str]:
    """Zmienne ``/etc/environment`` dla programów w piaskownicy, z zapisem poza łańcuchem narzędzi.

    ``dom`` to katalog domowy uruchomienia (zapisywalny w piaskownicy); ``pamiec`` — trwała
    pamięć zależności budów konta (Gradle, pnpm, npm, Maven), także zapisywalna. Bez niej
    zależności lądują w ``dom``. ``PATH`` zostaje z ``/etc/environment``; wywołujący, który
    składa własną ścieżkę programów, nadpisuje ją.
    """
    variables = system_environment()
    for name, subdirectory in TO_WRITE.items():
        if name in variables:
            variables[name] = str(home / subdirectory)
    database = memory or home / ".cache" / "budowy"
    for name, subdirectory in BUILD_DEPENDENCIES.items():
        variables[name] = str(database / subdirectory)
    variables["MAVEN_OPTS"] = f"-Dmaven.repo.local={database / 'maven'} -Dmaven.repo.local.tail={MAVEN_TAIL}"
    for name, subdirectory in LIBRARY_MEMORY.items():
        variables[name] = str(home / subdirectory)
    return variables


#: Trwała pamięć zależności budów (Gradle, pnpm, npm, Maven), osobna dla każdego konta, w katalogu
#: pamięci Nexusa (``Settings.cache_dir``). Budowa aplikacji Android pobiera ok. 1,4 GB, a katalog
#: zadania znika razem z nim; bez tej pamięci każda budowa pobierałaby wszystko od nowa (audyt zapisu
#: programów, N3). Wspólnej między kontami nie ma: zależność podłożona przez jedno konto trafiałaby
#: do budów innych. Znika z danymi konta (``usuwanie_konta``).
BUILD_MEMORY = "budowy-kont"
#: Pamięć konta większa niż limit jest czyszczona w całości przed uruchomieniem; rozmiar liczony
#: najwyżej raz na ``PAMIEC_BUDOW_SPRAWDZENIE_S``.
BUILD_MEMORY_LIMIT_B = 6 * 1024**3
BUILD_MEMORY_CHECK_S = 3600.0
SIZE_MARKER = ".rozmiar-sprawdzony"


def build_memory_directory(nexus_memory: Path, account: object) -> Path:
    """Katalog trwałej pamięci budów konta (bez zakładania)."""
    return nexus_memory / BUILD_MEMORY / str(account)


def build_memory(nexus_memory: Path, account: object) -> Path:
    """Trwała pamięć zależności budów konta: zakłada ją (``0700``) i pilnuje limitu rozmiaru.

    Rozmiar liczony bez wchodzenia w dowiązania (program w piaskownicy mógł je założyć); po
    przekroczeniu ``PAMIEC_BUDOW_LIMIT_B`` pamięć znika w całości — następna budowa pobiera
    zależności od nowa.
    """
    directory = build_memory_directory(nexus_memory, account)
    marker = directory / SIZE_MARKER
    try:
        if time.time() - marker.stat().st_mtime < BUILD_MEMORY_CHECK_S:
            return directory
    except OSError:
        pass
    if directory.is_dir() and _size(directory) > BUILD_MEMORY_LIMIT_B:
        shutil.rmtree(directory, ignore_errors=True)
    directory.mkdir(mode=0o700, parents=True, exist_ok=True)
    marker.touch()
    return directory


def _size(directory: Path) -> int:
    """Suma rozmiarów plików w drzewie, bez wchodzenia w dowiązania."""
    together = 0
    for path, _directories, files in os.walk(directory):
        for name in files:
            try:
                together += os.lstat(os.path.join(path, name)).st_size
            except OSError:
                continue
    return together


def gradle_settings(directory: Path) -> None:
    """``gradle.properties`` z przekaźnikiem sieci w ``GRADLE_USER_HOME`` (wrapper i demon Gradle).

    Zakłada plik tylko wtedy, gdy go nie ma — zmiany użytkownika zostają. Katalog bywa trwały
    i zapisywalny z piaskownicy (pamięć budów konta), więc zapis idzie przez deskryptory
    z ``O_NOFOLLOW``: podłożone dowiązanie nie skieruje go poza katalog. Rodzic katalogu
    (pamięć konta albo katalog domowy zadania) zakłada serwer.
    """
    from nexus_agent.sandbox.network_proxy import JAVA_PROPERTIES

    directory.parent.mkdir(parents=True, exist_ok=True)
    parent = os.open(directory.parent, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        try:
            os.mkdir(directory.name, 0o700, dir_fd=parent)
        except FileExistsError:
            pass
        try:
            gradle = os.open(directory.name, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=parent)
        except OSError:
            return  # dowiązanie albo plik w miejscu katalogu — nic nie zapisujemy
        try:
            flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW
            file = os.open("gradle.properties", flags, 0o644, dir_fd=gradle)
        except OSError:
            return
        finally:
            os.close(gradle)
    finally:
        os.close(parent)
    with os.fdopen(file, "w", encoding="utf-8") as stream:
        stream.write("# Przekaźnik sieci piaskownicy Nexusa (wrapper i demon Gradle).\n")
        stream.writelines(f"systemProp.{name}={value}\n" for name, value in JAVA_PROPERTIES.items())


def bazelrc(memory: Path | None) -> str:
    """Treść ``~/.bazelrc`` uruchomienia: katalog wyjściowy Bazela poza projektem.

    Domyślny (``~/.cache/bazel``) leży w katalogu domowym uruchomienia, a ten — wewnątrz katalogu
    roboczego albo projektu, i Bazel odmawia budowy („The repo contents cache … is inside the main
    repo”). W pamięci budów konta, a bez niej w ``/tmp`` piaskownicy.
    """
    return f"startup --output_user_root={memory / 'bazel' if memory else '/tmp/bazel'}\n"


# --- programy piszące we własnej instalacji ------------------------------------------------
#
# Łańcuch narzędzi jest w piaskownicy tylko do odczytu, a kilka programów pisze przy pracy we
# własnej instalacji, czego nie da się przekierować zmienną (audyt programów tylko do odczytu,
# rozdz. 6): Flutter otwiera blokadę ``bin/cache/lockfile`` przy każdym starcie, a budowa Androida
# zakłada ``.gradle``, ``build`` i ``.kotlin`` w katalogu wtyczki Gradle
# ``packages/flutter_tools/gradle`` (Gradle buduje go jako „included build” i wymaga zapisywalnego
# katalogu — bez tego „The settings are not yet available for build.”); Lighthouse (``smokehouse``)
# pisze w ``lighthouse/.tmp``. Programu się nie kopiuje (zasada właściciela: ``/danaco/programy``
# bez zapisu i bez kopii programów w zadaniach):
#
# * plik zmieniany w miejscu (blokada) — pusty plik zadania podpięty na jego miejsce;
# * katalog, w którym program zakłada nowe wpisy — warstwa overlay ``bwrap`` (``--overlay-src``):
#   dolna warstwa to katalog programu tylko do odczytu, górna i robocza leżą w katalogu zadania.
#   Program widzi swoje źródła i dopisuje obok nich; zapis ląduje w górnej warstwie zadania
#   i znika razem z nim. Overlay bez roota nie skopiuje w górę wpisu należącego do roota
#   (EOVERFLOW), dlatego punktem jest katalog, w którym program tylko dopisuje.
#
# Warstwę zakłada zewnętrzny ``bwrap`` uruchamiany przez Nexusa: w piaskownicy zagnieżdżony
# ``bwrap`` jest zabroniony (AppArmor ``unpriv_bwrap``), więc nakładki ``bin/`` widzą punkt już
# zapisywalny i uruchamiają program wprost.

_FLUTTER = program_path("flutter")
_GRADLE_PLUGIN = _FLUTTER / "packages" / "flutter_tools" / "gradle"
_LIGHTHOUSE_TMP = program_path("node", "lib", "node_modules", "lighthouse", ".tmp")
#: Plik albo katalog programu → nazwa miejsca zapisu w katalogu zadania. Plik: podpięcie pustego
#: pliku; katalog: warstwa overlay. Punkty muszą istnieć w programie (zakłada je instalacja).
SDK_WRITE = (
    (_FLUTTER / "bin" / "cache" / "lockfile", "flutter.lockfile"),
    (_GRADLE_PLUGIN, "flutter-gradle"),
    (_LIGHTHOUSE_TMP, "lighthouse-tmp"),
)


@dataclass(frozen=True)
class Overlay:
    """Warstwa overlay nad katalogiem programu: ``cel`` (dolna, tylko do odczytu), ``gora`` i ``praca``."""

    target: Path
    gora: Path
    work: Path


def sdk_write(directory: Path) -> tuple[tuple[Path, Path] | Overlay, ...]:
    """Miejsca zapisu programów w ``katalog`` — dla ``polecenie(pliki=…)``.

    Nic nie jest kopiowane: plik blokady jest pusty, a warstwy overlay mają puste katalogi ``gora``
    i ``praca`` (ten sam system plików — wymóg overlay). ``katalog`` ma być świeży i niewidoczny dla
    żadnej działającej piaskownicy (``tempfile.mkdtemp`` w katalogu zadania): zakłada go proces
    roboczy poza piaskownicą, a dowiązanie podłożone w katalogu z prawem zapisu skierowałoby zapis
    poza niego. Punkty, których w łańcuchu nie ma (serwer bez Fluttera, CI), są pomijane.
    """
    place: list[tuple[Path, Path] | Overlay] = []
    for target, name in SDK_WRITE:
        miejsce = directory / name
        if target.is_file():
            miejsce.touch()
            place.append((miejsce, target))
        elif target.is_dir():
            (miejsce / "gora").mkdir(parents=True)
            (miejsce / "praca").mkdir()
            place.append(Overlay(target=target, gora=miejsce / "gora", work=miejsce / "praca"))
    return tuple(place)


def delete_tree(path: Path) -> None:
    """``shutil.rmtree`` także dla katalogu roboczego warstwy overlay.

    Jądro zakłada w katalogu roboczym overlay (``Nakladka.praca``) podkatalog ``work`` z prawami
    000; ``rmtree`` nie wejdzie do niego i zostawiłby całe drzewo zadania. Katalogi bez prawa
    odczytu (własne konta) dostają je przed usunięciem.
    """
    for root, directories, _files in os.walk(path):
        for name in directories:
            full = os.path.join(root, name)
            if not os.path.islink(full) and not os.access(full, os.R_OK | os.W_OK | os.X_OK):
                with contextlib.suppress(OSError):
                    os.chmod(full, 0o700)
    shutil.rmtree(path, ignore_errors=True)


#: Chrome nie uruchamia w piaskownicy własnej piaskownicy: wewnątrz ``bwrap`` jądro nie pozwala
#: założyć zagnieżdżonej przestrzeni użytkownika, więc ``mmdc``, ``marp`` i ``lighthouse`` kończyły
#: się „No usable sandbox!”. Izolację zapewnia ``bwrap`` (Playwright i tak uruchamia Chromium
#: z ``--no-sandbox``), a Chrome dostaje tę flagę z nakładki w katalogu uruchomienia, wskazanej
#: zmiennymi, z których biorą przeglądarkę puppeteer, marp, lighthouse i Flutter.
CHROME = TOOLCHAIN / "bin" / "chrome"
CHROME_VARIABLES = ("PUPPETEER_EXECUTABLE_PATH", "CHROME_PATH", "CHROME_EXECUTABLE", "CHROME_BIN")


def chrome_overlay(directory: Path) -> dict[str, str]:
    """Zakłada ``katalog/chrome`` (Chrome z ``--no-sandbox``) i zwraca zmienne, które go wskazują.

    ``katalog`` musi być widoczny w piaskownicy pod tą samą ścieżką i świeży (zasady jak w
    ``zapis_sdk``). Bez Chrome na serwerze — nic.
    """
    if not CHROME.exists():
        return {}
    directory.mkdir(parents=True, exist_ok=True)
    overlay = directory / "chrome"
    overlay.write_text(f'#!/bin/sh\nexec {CHROME} --no-sandbox "$@"\n', encoding="utf-8")
    overlay.chmod(0o755)
    return dict.fromkeys(CHROME_VARIABLES, str(overlay))


def bwrap_environment() -> dict[str, str]:
    """Środowisko samego procesu ``bwrap``.

    ``--clearenv`` czyści środowisko programu, ale nie procesu ``bwrap``, który w piaskownicy
    jest procesem 1: jego ``/proc/1/environ`` czyta każde polecenie agenta. Proces roboczy
    przekazywał tu całe swoje środowisko (adres bazy, ścieżki do kluczy, token CLI).
    """
    return {"PATH": "/usr/bin:/bin"}


def find_bwrap() -> str:
    """Ścieżka do ``bwrap`` albo pusty napis, gdy program nie jest zainstalowany."""
    return shutil.which("bwrap") or ""


@functools.cache
def available() -> bool:
    """Czy piaskownica działa na tym systemie (``bwrap`` uruchamia proces testowy)."""
    program = find_bwrap()
    if not program:
        return False
    try:
        # Bez ``--share-net``, jak domyślna piaskownica: sprawdzenie obejmuje własną przestrzeń sieciową.
        check = [program, "--unshare-all", "--ro-bind", "/usr", "/usr"]
        for target, symlink in SYSTEM_LINKS:
            if Path(symlink).is_symlink():
                check += ["--symlink", target, symlink]
        result = subprocess.run(  # noqa: S603 - stała lista argumentów
            [*check, "--", "/usr/bin/true"],
            capture_output=True,
            timeout=20,
            check=False,
        )
    except (OSError, subprocess.SubprocessError):
        return False
    if result.returncode != 0:
        logger.warning("bwrap nie działa na tym systemie: %s", result.stderr.decode("utf-8", "replace")[:200])
    return result.returncode == 0


def _npmrc_with_login(path: Path) -> bool:
    try:
        content = path.read_bytes()[:65_536].decode("utf-8", "replace")
    except OSError:
        # Plik, którego konto usługi nie przeczyta, i tak jest dla agenta pusty.
        return True
    return bool(LOGIN_NPMRC.search(content))


def _secret_after_name(name: str) -> bool | None:
    """Rozstrzygnięcie po samej nazwie pliku; ``None`` — o ``.npmrc`` rozstrzyga treść."""
    name = name.lower()
    if name in SECRET_NAMES:
        return True
    if name.endswith(SECRETS_PATTERNS):
        return False
    if (name.endswith(".env") and name not in SECRETS_ENV_EXCEPTIONS) or name.startswith(".env."):
        return True
    return None if name == ".npmrc" else False


def secret_file(path: Path) -> bool:
    """Czy plik łańcucha narzędzi jest sekretem do zasłonięcia (wzorce wyżej)."""
    after_name = _secret_after_name(path.name)
    return _npmrc_with_login(path) if after_name is None else after_name


def _search_secret(root: Path) -> tuple[Path, ...]:
    """Zwykłe pliki z sekretami w łańcuchu (bez dowiązań), z limitem głębokości.

    Nazwę sprawdza przed wywołaniami systemowymi: kandydatów jest kilkadziesiąt na ponad sto tysięcy
    plików, a ``stat`` każdego pliku na zimnej pamięci dysku był głównym kosztem przeszukania.
    """
    start = time.monotonic()
    found: list[Path] = []
    for directory, subdirectories, files in os.walk(root):
        miejsce = Path(directory)
        depth = len(miejsce.relative_to(root).parts)
        skipped = SECRETS_SKIPPED | SECRETS_SKIPPED_ROOT if depth == 0 else SECRETS_SKIPPED
        subdirectories[:] = [] if depth >= SECRETS_DEPTH else [n for n in subdirectories if n not in skipped]
        for name in files:
            if _secret_after_name(name) is False:
                continue
            path = miejsce / name
            try:
                if not path.is_symlink() and path.is_file() and secret_file(path):
                    found.append(path)
            except OSError:
                # Pliku, którego konto usługi nie sprawdzi (katalog bez prawa przejścia), nie przeczyta
                # ono też w piaskownicy — jeden taki plik nie może wywrócić całego przeszukania.
                continue
    logger.info(
        "Piaskownica: %d plików z sekretami w %s zasłoniętych (przeszukanie %.1f s).",
        len(found),
        root,
        time.monotonic() - start,
    )
    return tuple(sorted(found))


_secrets: dict[Path, tuple[float, tuple[Path, ...]]] = {}
_refreshed_secrets: set[Path] = set()
_secret_lock = threading.Lock()
#: Lista sekretów łańcucha przekazana przez workera serwerowi MCP (nowy proces na każde połączenie
#: CLI) — bez niej pierwsze ``run_program`` każdej sesji przeszukiwałoby łańcuch od nowa. Zmienna,
#: a nie plik: katalogi zadania są w piaskownicy CLI do zapisu.
SECRET_VARIABLE = "NEXUS_SEKRETY_LANCUCHA"
#: Pierwsze przeszukanie łańcucha idzie raz: równoległe wywołania czekają na jego wynik.
_first_search = threading.Lock()


def _refresh_secrets(root: Path) -> tuple[Path, ...]:
    """Przeszukanie i zapis listy. Błąd przeszukania nie zapisuje niczego (dawniej pusta lista na
    ``SEKRETY_WAZNOSC_S`` — piaskownica bez zasłon): pierwsze wywołanie zgłasza go dalej, więc
    polecenie piaskownicy nie powstaje, a odświeżenie w tle zostawia poprzednią, pełną listę."""
    try:
        list_ = _search_secret(root)
    except BaseException:
        with _secret_lock:
            _refreshed_secrets.discard(root)
        logger.exception("Piaskownica: nie udało się przeszukać %s — lista sekretów bez zmian.", root)
        raise
    with _secret_lock:
        _secrets[root] = (time.monotonic(), list_)
        _refreshed_secrets.discard(root)
    return list_


def secret_files(root: Path | None = None) -> tuple[Path, ...]:
    """Pliki z sekretami w łańcuchu narzędzi do zasłonięcia w piaskownicy.

    Pierwsze wywołanie w procesie przeszukuje łańcuch (pomiar: ok. 0,3 s na ciepłej pamięci dysku);
    równoległe pierwsze wywołania czekają na to jedno przeszukanie. Kod asynchroniczny przygotowuje
    listę przez ``przygotuj_sekrety`` (w wątku), a procesy rozgrzewają ją przy starcie
    (``przygotuj``). Potem lista żyje ``SEKRETY_WAZNOSC_S`` i odświeża się w tle, a do tego czasu
    obowiązuje poprzednia — uruchomienie programu nie czeka na przeszukiwanie. Plik usunięty
    w międzyczasie wypada z listy (``polecenie`` zasłania wyłącznie istniejące).
    """
    root = root or TOOLCHAIN
    with _secret_lock:
        passed = os.environ.get(SECRET_VARIABLE)
        if root == TOOLCHAIN and root not in _secrets and passed is not None:
            _secrets[root] = (
                time.monotonic(),
                tuple(Path(path) for path in passed.split(os.pathsep) if path),
            )
        write = _secrets.get(root)
        fresh = write is not None and time.monotonic() - write[0] < SECRETS_VALIDITY_S
        in_background = write is not None and not fresh and root not in _refreshed_secrets
        if in_background:
            _refreshed_secrets.add(root)
    if write is None:
        with _first_search:
            with _secret_lock:
                write = _secrets.get(root)
            if write is None:
                return _refresh_secrets(root)
        return write[1]
    if in_background:
        watek = threading.Thread(
            target=_refresh_secrets, args=(root,), name="sekrety-piaskownicy", daemon=True
        )
        watek.start()
    return write[1]


def secrets_for_mcp_process() -> dict[str, str]:
    """Zmienna z listą sekretów łańcucha dla serwera MCP — tylko gdy lista jest pełna i świeża."""
    with _secret_lock:
        write = _secrets.get(TOOLCHAIN)
    if write is None or time.monotonic() - write[0] >= SECRETS_VALIDITY_S:
        return {}
    return {SECRET_VARIABLE: os.pathsep.join(str(path) for path in write[1])}


def forget_secrets() -> None:
    """Czyści zapamiętaną listę (następne wywołanie przeszuka łańcuch od nowa)."""
    with _secret_lock:
        _secrets.clear()
        _refreshed_secrets.clear()


def enabled_masking() -> bool:
    """Przełącznik ``NEXUS_SANDBOX_MASK_SECRETS`` (domyślnie włączony; D10)."""
    from nexus_agent.config import get_settings

    return get_settings().sandbox_mask_secrets


def prepare() -> None:
    """Rozgrzewka przy starcie procesu (w wątku): sprawdzenie ``bwrap`` i lista sekretów łańcucha.

    Oba kroki są leniwe i synchroniczne — bez rozgrzewki pierwsze polecenie piaskownicy po starcie
    API albo workera wykonałoby je w pętli zdarzeń i zatrzymało wszystkie żądania procesu.
    """
    if not available():
        return
    if TOOLCHAIN.is_dir() and enabled_masking():
        secret_files(TOOLCHAIN)


async def prepare_secrets() -> None:
    """Lista sekretów gotowa, zanim kod asynchroniczny zbuduje polecenie piaskownicy.

    Pierwsze przeszukanie idzie w wątku; gotowa lista (także przeterminowana, którą odświeża wątek
    w tle) nie kosztuje skoku do wątku.
    """
    if not (TOOLCHAIN.is_dir() and enabled_masking()):
        return
    with _secret_lock:
        ready = TOOLCHAIN in _secrets
    if not ready:
        await asyncio.to_thread(secret_files, TOOLCHAIN)


def empty_file() -> Path:
    """Pusty plik tylko do odczytu, którym piaskownica zasłania pliki z sekretami."""
    file = etc_directory() / "pusty"
    if not file.is_file() or file.stat().st_size:
        file.unlink(missing_ok=True)
        file.write_bytes(b"")
        file.chmod(0o444)
    return file


def _write_directories(write: tuple[Path, ...]) -> list[Path]:
    """Katalogi do zapisu bez powtórzeń i bez ścieżek zawartych w innych."""
    unique: list[Path] = []
    for directory in sorted({path.resolve() for path in write if path}, key=lambda p: len(p.parts)):
        if any(directory.is_relative_to(above) for above in unique):
            continue
        unique.append(directory)
    return unique


def _etc_content() -> dict[str, str]:
    """``passwd``, ``group`` i ``hosts`` piaskownicy: tylko bieżące konto, bez kont i nazw serwera.

    Katalog domowy w ``passwd`` to ``/tmp`` — Java bierze ``user.home`` z ``getpwuid``, a nie
    z ``HOME``, a ``/tmp`` w piaskownicy jest zapisywalny.
    """
    uid, gid = os.getuid(), os.getgid()
    try:
        account = pwd.getpwuid(uid).pw_name
    except KeyError:
        account = "agent"
    try:
        group_name = grp.getgrgid(gid).gr_name
    except KeyError:
        group_name = account
    passwd = ["root:x:0:0:root:/root:/usr/sbin/nologin"]
    if uid not in (0, 65534):
        passwd.append(f"{account}:x:{uid}:{gid}::/tmp:/bin/bash")
    passwd.append("nobody:x:65534:65534:nobody:/nonexistent:/usr/sbin/nologin")
    group = ["root:x:0:"]
    if gid not in (0, 65534):
        group.append(f"{group_name}:x:{gid}:")
    group.append("nogroup:x:65534:")
    hosts = f"127.0.0.1\tlocalhost {HOST_NAME}\n::1\tlocalhost ip6-localhost ip6-loopback\n"
    return {"passwd": "\n".join(passwd) + "\n", "group": "\n".join(group) + "\n", "hosts": hosts}


_etc_directory: Path | None = None
_etc_lock = threading.Lock()


def etc_directory() -> Path:
    """Katalog z plikami ``/etc`` generowanymi dla piaskownicy, zakładany raz na proces.

    Znika po sprzątaniu katalogu tymczasowego, a proces roboczy żyje tygodniami — wtedy
    powstaje od nowa, zamiast psuć każde uruchomienie błędem ``bwrap`` o braku źródła.
    """
    global _etc_directory
    with _etc_lock:
        contents = _etc_content()
        directory = _etc_directory
        if directory is None or any(
            not (directory / name).is_file() or (directory / name).read_text(encoding="utf-8") != content
            for name, content in contents.items()
        ):
            directory = Path(tempfile.mkdtemp(prefix="nexus-etc-"))
            for name, content in contents.items():
                (directory / name).write_text(content, encoding="utf-8")
            _etc_directory = directory
        return directory


def _etc_mounting() -> list[str]:
    """Argumenty ``bwrap`` składające ``/etc`` z wykazu dozwolonych i plików generowanych."""
    args = ["--dir", str(ETC)]
    for entry in ALLOWED_ETC_PATHS:
        path = ETC / entry
        if path.is_symlink():
            # Dowiązanie zostaje dowiązaniem (``resolv.conf`` prowadzi do ``/run/systemd/resolve``).
            args += ["--symlink", os.readlink(path), str(path)]
        elif path.exists():
            args += ["--ro-bind", str(path), str(path)]
    generowane = etc_directory()
    for name in _etc_content():
        args += ["--ro-bind", str(generowane / name), str(ETC / name)]
    return args


def command(
    program: str,
    cli_command: list[str],
    *,
    cwd: Path,
    write: tuple[Path, ...],
    read: tuple[Path, ...] = (),
    network: bool = False,
    proxy: Join | None = None,
    process_environment: dict[str, str] | None = None,
    files: tuple[tuple[Path, Path] | Overlay, ...] = (),
    directories_only_read: tuple[tuple[Path, Path], ...] = (),
    empty_dirs: tuple[Path, ...] = (),
) -> list[str]:
    """Owija polecenie CLI w ``bwrap``.

    ``zapis`` to katalogi, w których agent ma pracować (projekt, profil sesji, katalog
    roboczy zadania); ``odczyt`` to dodatkowe katalogi tylko do odczytu; ``siec`` wpuszcza
    proces do sieci hosta — wyłącznie wyjście awaryjne, domyślnie przestrzeń sieciowa jest
    pusta; ``posrednik`` (``posrednik_sieci.Lacze``) daje internet przez pośrednika: katalog
    łącza do zapisu, zmienne ``HTTP(S)_PROXY`` i start przekaźnika przed poleceniem — nie łączy
    się z ``siec``; ``srodowisko_procesu`` to komplet zmiennych widocznych w środku — bez niego
    wchodzi sam wykaz z ``srodowisko()``; ``pliki`` to pary (plik albo katalog zapisywalny,
    ścieżka w środku) i warstwy ``Nakladka`` dla programów, które piszą w swoim katalogu tylko do
    odczytu (blokada i wtyczka Gradle Fluttera, ``lighthouse/.tmp`` — ``zapis_sdk``) — cel musi istnieć;
    ``katalogi_tylko_odczyt`` to pary (katalog,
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
    if network and proxy is not None:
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
        # Katalog gniazd użytkownika: gpg-agent zakłada w nim gniazda, a bez niego — w katalogu
        # GNUPGHOME, którego ścieżka w katalogu zadania przekracza 108 bajtów gniazda.
        "--perms",
        "0700",
        "--dir",
        f"/run/user/{os.getuid()}",
    ]
    # Domyślnie własna przestrzeń sieciowa bez łącza: pętla zwrotna serwera jest poza zasięgiem,
    # a internet daje wyłącznie ``posrednik``. Sieć hosta tylko jako wyjście awaryjne.
    if network:
        args.insert(2, "--share-net")
    # ``/etc/resolv.conf`` jest tu dowiązaniem do ``/run/systemd/resolve``; bez tego katalogu
    # w piaskownicy nie działa rozwiązywanie nazw, czyli nie działa ani silnik, ani sieć narzędzi.
    if DNS_RUNTIME.is_dir():
        args += ["--ro-bind", str(DNS_RUNTIME), str(DNS_RUNTIME)]
    for directory in SYSTEM_RO:
        if Path(directory).is_dir():
            args += ["--ro-bind", directory, directory]
    args += _etc_mounting()
    args += ["--hostname", HOST_NAME]
    for target, symlink in SYSTEM_LINKS:
        if Path(symlink).is_symlink():
            args += ["--symlink", target, symlink]
    if TOOLCHAIN.is_dir():
        args += ["--ro-bind", str(TOOLCHAIN), str(TOOLCHAIN)]
        if enabled_masking():
            # Po montażu łańcucha: pusty plik przykrywa plik z sekretem pod tą samą ścieżką.
            empty = str(empty_file())
            for file in secret_files(TOOLCHAIN):
                if file.is_file() and not file.is_symlink():
                    args += ["--ro-bind", empty, str(file)]
    for directory in read:
        if directory and directory.is_dir():
            full = directory.resolve()
            args += ["--ro-bind", str(full), str(full)]
            if full == SERVER_MEMORY and ACCOUNT_MEMORY.is_dir():
                args += ["--tmpfs", str(ACCOUNT_MEMORY)]
    for directory in empty_dirs:
        args += ["--tmpfs", str(directory.resolve())]
    for directory in _write_directories((*write, proxy.directory) if proxy is not None else write):
        args += ["--bind", str(directory), str(directory)]
    # Po montowaniach tylko do odczytu: podpięcie pliku albo katalogu przykrywa jego odpowiednik
    # z łańcucha, a warstwa overlay daje zapis nad katalogiem programu (``zapis_sdk``).
    for miejsce in files:
        if isinstance(miejsce, Overlay):
            if miejsce.target.is_dir() and miejsce.gora.is_dir() and miejsce.work.is_dir():
                args += [
                    "--overlay-src",
                    str(miejsce.target),
                    "--overlay",
                    str(miejsce.gora.resolve()),
                    str(miejsce.work.resolve()),
                    str(miejsce.target),
                ]
            continue
        source, target = miejsce
        if (source.is_file() or source.is_dir()) and target.exists():
            args += ["--bind", str(source.resolve()), str(target)]
    # Po katalogach zapisu: katalog tylko do odczytu przykrywa pusty punkt montowania w nich.
    for source, target in directories_only_read:
        if source.is_dir() and target.is_dir():
            args += ["--ro-bind", str(source.resolve()), str(target)]
    # Ścieżki muszą być bezwzględne: w piaskownicy nie ma katalogu bieżącego procesu
    # roboczego, więc ścieżka względna wskazywałaby tam, gdzie nic nie zamontowano.
    variables = dict(process_environment or srodowisko())
    if proxy is not None:
        # Adres przekaźnika wygrywa z tym, co przyszło z serwera — innego pośrednika w pustej
        # przestrzeni sieciowej i tak nie widać.
        variables.update(proxy.variables)
        if "MAVEN_OPTS" in variables:
            from nexus_agent.sandbox.network_proxy import MAVEN_VIA_PROXY

            variables["MAVEN_OPTS"] = f"{variables['MAVEN_OPTS']} {MAVEN_VIA_PROXY}".strip()
        cli_command = proxy.command(cli_command)
    for name, value in variables.items():
        args += ["--setenv", name, value]
    args += ["--chdir", str(cwd.resolve()), "--"]
    if Path(PRLIMIT).is_file():
        args += [PRLIMIT, "--core=0:0", "--"]
    return [*args, *cli_command]
