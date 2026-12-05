# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/agent-domain/src/nexus_agent/sandbox/bwrap_constants.py
# Responsibility:   Implements bwrap_constants.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl

"""Stałe piaskownicy: wykaz /etc, ścieżki łańcucha narzędzi, wzorce sekretów i limity
pamięci budów."""

from __future__ import annotations

import re
from pathlib import Path

from nexus_agent.programs.paths import program_path

# Stała wymienia katalogi systemowe montowane tylko do odczytu. ``/etc`` wchodzi wyłącznie wykazem
# ``ETC_DOZWOLONE``.
SYSTEM_RO = ("/usr",)


ETC = Path("/etc")


#: Wpisy ``/etc``, bez których programy serwera nie działają — reszta (``caddy``, ``systemd``,
#: ``ssh``, ``sudoers``, ``cron*``, ``postgresql``, ``environment``…) w piaskownicy nie istnieje.
#: Z ``danaco`` wchodzi wyłącznie podkatalog ``klucze``. Wykaz dozwolonych, nie zasłanianych: nowy
#: katalog konfiguracji usługi na serwerze nie wycieka sam z siebie. Nieobecne wpisy są pomijane.
ALLOWED_ETC_PATHS = (
    # Stała wymienia pliki konsolidatora i rozwiązywania nazw.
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
    # Stała wymienia kroje, grafikę i okna (Xvfb, GTK, Qt, Vulkan).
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
    # Stała wymienia pozostałe pliki czytane przez programy.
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


# ``/bin``, ``/lib`` i tak dalej są na tym systemie dowiązaniami do ``/usr`` – odtwarzamy je.
SYSTEM_LINKS = (
    ("usr/bin", "/bin"),
    ("usr/sbin", "/sbin"),
    ("usr/lib", "/lib"),
    ("usr/lib64", "/lib64"),
)


# Stała wskazuje łańcuch narzędzi serwera: programy, nie dane. Bez tego moduł Kod nie ma czym
# pracować.
TOOLCHAIN = Path("/danaco-nexus/danaco-programs")


# Sekcja obejmuje pliki z sekretami w łańcuchu narzędzi.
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


#: Plik ``.npmrc`` jest zasłaniany tylko z danymi logowania do rejestru.
LOGIN_NPMRC = re.compile(r"_auth(?:token)?\s*=|_password\s*=|:username\s*=", re.IGNORECASE)


#: Stałe opisują przeszukiwanie łańcucha: głębokość katalogów, katalogi pomijane i ważność wyniku.
#: Limitu czasu
#: nie ma:
#: przeszukanie urwane w połowie zostawiałoby pliki z sekretami bez zasłony (pomiar: ok. 0,3 s).
SECRETS_DEPTH = 6


SECRETS_SKIPPED = frozenset(
    {"node_modules", ".git", "__pycache__", "site-packages", "dist-packages"}
)


#: Stała wymienia katalogi pierwszego poziomu łańcucha bez sekretów do zasłonięcia (patrz wyżej).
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


# Sekcja obejmuje środowisko programów serwera.
#
# Programy łańcucha narzędzi biorą położenia SDK i pamięci podręcznych z ``/etc/environment``
# (pełny PATH, Rust, Java, Go, Android, modele). W piaskownicy katalog programów serwera i
# ``/danaco/cache``
# są tylko do odczytu, więc każda zmienna wskazująca katalog, do którego program pisze, dostaje
# katalog zapisu uruchomienia. Inaczej ``pnpm add`` kończył się „Failed to write cafs … Read-only
# file system”, a ``mvn`` i ``npm`` błędem ``EROFS`` (audyt zapisu programów).

#: Stała opisuje środowisko systemu: pełny PATH i położenia SDK (Rust, Java, Go, przeglądarki,
#: modele).
SYSTEM_ENVIRONMENT = Path("/etc/environment")


#: Zmienne ``/etc/environment`` wskazujące katalogi, do których program pisze — podkatalog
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


#: Zależności budów leżą w podkatalogu pamięci budów (``program_environment(memory=…)``), a bez niej
#: katalogu domowego. Ustawiane zawsze: bez zmiennej nakładka podstawia katalog wspólny, w
#: piaskownicy tylko do odczytu (``zasoby/pnpm/store``, ``/danaco/cache/npm``,
#: ``/danaco/cache/gradle``).
BUILD_DEPENDENCIES = {
    "GRADLE_USER_HOME": "gradle",
    "PNPM_CONFIG_STORE_DIR": "pnpm/store",
    "PNPM_CONFIG_CACHE_DIR": "pnpm/cache",
    "npm_config_cache": "npm",
}


#: Wspólne pamięci serwera (modele, moduły Go, zależności Gradle i Mavena) są w piaskownicy tylko do
#: odczytu.
SERVER_MEMORY = Path("/danaco/cache")


#: Pamięci kont serwera (``admin``, ``agent`` i konta Nexusa) w ``PAMIEC_SERWERA`` są w
#: piaskownicy zawsze pustym ``tmpfs``. Katalog konta usługi jest czytelny dla procesu w
#: piaskownicy, a zbierałby
#: pliki programów uruchamianych dla wszystkich klientów poza piaskownicą.
ACCOUNT_MEMORY = SERVER_MEMORY / "konta"


#: Wspólne repozytorium Mavena: ogon tylko do odczytu (``maven.repo.local.tail``, Maven 3.9) —
#: zależność, która tam jest, nie jest pobierana drugi raz; nowa trafia do repozytorium prywatnego.
MAVEN_TAIL = SERVER_MEMORY / "maven"


#: Pamięci bibliotek (numba w librosie, matplotlib) zawsze leżą u siebie.
LIBRARY_MEMORY = {"NUMBA_CACHE_DIR": ".cache/numba", "MPLCONFIGDIR": ".cache/matplotlib"}


#: Trwała pamięć zależności budów (Gradle, pnpm, npm, Maven), osobna dla każdego konta, w katalogu
#: pamięci Nexusa (``Settings.cache_dir``). Budowa aplikacji Android pobiera ok. 1,4 GB, a katalog
#: zadania znika razem z nim; bez tej pamięci każda budowa pobierałaby wszystko od nowa (audyt
#: zapisu
#: programów). Wspólnej między kontami nie ma: zależność podłożona przez jedno konto trafiałaby
#: do budów innych. Znika z danymi konta (``usuwanie_konta``).
BUILD_MEMORY = "budowy-kont"


#: Pamięć konta większa niż limit jest czyszczona w całości przed uruchomieniem; rozmiar liczony
#: najwyżej raz na ``PAMIEC_BUDOW_SPRAWDZENIE_S``.
BUILD_MEMORY_LIMIT_B = 6 * 1024**3


BUILD_MEMORY_CHECK_S = 3600.0


SIZE_MARKER = ".rozmiar-sprawdzony"


# Sekcja obejmuje programy piszące we własnej instalacji.
#
# Łańcuch narzędzi jest w piaskownicy tylko do odczytu, a kilka programów pisze przy pracy we
# własnej instalacji, czego nie da się przekierować zmienną (audyt programów tylko do odczytu,
# rozdz. 6): Flutter otwiera blokadę ``bin/cache/lockfile`` przy każdym starcie, a budowa Androida
# zakłada ``.gradle``, ``build`` i ``.kotlin`` w katalogu wtyczki Gradle
# ``packages/flutter_tools/gradle`` (Gradle buduje go jako „included build” i wymaga zapisywalnego
# katalogu — bez tego „The settings are not yet available for build.”); Lighthouse (``smokehouse``)
# pisze w ``lighthouse/.tmp``. Programu się nie kopiuje, bo zasada właściciela zabrania zapisu
# w katalogu programów serwera i kopiowania programów w zadaniach. Zapis umożliwiają dwa
# sposoby.
#
# Pierwszy dotyczy pliku zmienianego w miejscu (blokady): na jego miejsce trafia pusty plik
# zadania.
#
# Drugi dotyczy katalogu, w którym program zakłada nowe wpisy: działa tu warstwa overlay
# ``bwrap`` (``--overlay-src``). Dolna warstwa to katalog programu tylko do odczytu, a górna
# i robocza leżą w katalogu zadania. Program widzi swoje źródła i dopisuje obok nich, a zapis
# ląduje w górnej warstwie zadania i znika razem z nim. Overlay bez roota nie skopiuje w górę
# wpisu należącego do roota (EOVERFLOW), dlatego punktem jest katalog, w którym program tylko
# dopisuje.

# Warstwę zakłada zewnętrzny ``bwrap`` uruchamiany przez Nexusa: w piaskownicy zagnieżdżony
# ``bwrap`` jest zabroniony (AppArmor ``unpriv_bwrap``), więc nakładki ``bin/`` widzą punkt już
# zapisywalny i uruchamiają program wprost.

FLUTTER = program_path("flutter")


GRADLE_PLUGIN = FLUTTER / "packages" / "flutter_tools" / "gradle"


LIGHTHOUSE_TMP = program_path("node", "lib", "node_modules", "lighthouse", ".tmp")


#: Klasa opisuje plik albo katalog programu — nazwę miejsca zapisu w katalogu zadania. Dla pliku
#: podpina się pusty plik; dla katalogu zakłada się warstwę overlay. Punkty muszą istnieć w
#: programie (zakłada je instalacja).
SDK_WRITE = (
    (FLUTTER / "bin" / "cache" / "lockfile", "flutter.lockfile"),
    (GRADLE_PLUGIN, "flutter-gradle"),
    (LIGHTHOUSE_TMP, "lighthouse-tmp"),
)


#: Chrome nie uruchamia w piaskownicy własnej piaskownicy: wewnątrz ``bwrap`` jądro nie pozwala
#: założyć zagnieżdżonej przestrzeni użytkownika, więc ``mmdc``, ``marp`` i ``lighthouse`` kończyły
#: się „No usable sandbox!”. Izolację zapewnia ``bwrap`` (Playwright i tak uruchamia Chromium
#: z ``--no-sandbox``), a Chrome dostaje tę flagę z nakładki w katalogu uruchomienia, wskazanej
#: zmiennymi, z których biorą przeglądarkę puppeteer, marp, lighthouse i Flutter.
CHROME = TOOLCHAIN / "bin" / "chrome"


CHROME_VARIABLES = ("PUPPETEER_EXECUTABLE_PATH", "CHROME_PATH", "CHROME_EXECUTABLE", "CHROME_BIN")


#: Lista sekretów łańcucha przekazana przez workera serwerowi MCP (nowy proces na każde połączenie
#: CLI) — bez niej pierwsze ``run_program`` każdej sesji przeszukiwałoby łańcuch od nowa. Zmienna,
#: a nie plik: katalogi zadania są w piaskownicy CLI do zapisu.
SECRET_VARIABLE = "DANACO_NEXUS_2_TOOLCHAIN_SECRETS"

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
