"""Strefy środowisk: prawdziwy Windows 11, Android 15 i Linux (Debian 13) do budowy i testów aplikacji.

Maszyny stoją poza Nexusem: usługa ``danaco-srodowiska`` (konto techniczne z dostępem do Dockera
i KVM) trzyma w każdej strefie jeden wzorzec, stałą liczbę gniazd (maszyn) i kolejkę z priorytetami
(produkcja Nexusa przed pracą właściciela i agentów) — każda sesja startuje z czystego obrazu
wzorcowego na własnej warstwie różnicowej, a po końcu sesji warstwa i katalog wymiany znikają.
Program z ``/danaco/programy``, który projekt musi przerobić, trafia do maszyny operacją
``przeslij_program`` — katalog programów zostaje tylko do odczytu. Nexus łączy się z usługą
gniazdem uniksowym (``Settings.environments_socket``) z serwera
MCP, który działa poza piaskownicą — piaskownica nie dostaje ani tego gniazda, ani Dockera, ani KVM,
więc kod klienta nie ma drogi do roota serwera.

Tożsamość zadania (konto i rozmowa) bierze się ze zmiennych serwera MCP ustawionych przez runner,
nie z argumentów modelu: zadanie nie może podszyć się pod cudzą sesję. Projekt to katalog sesji
modułu Kod (``NEXUS_KATALOG_PROJEKTU``) albo projekt konta wskazany nazwą. Projekt idzie do maszyny
archiwum tar bez dowiązań; wyniki wracają do ``wyniki-<strefa>/`` w projekcie po sprawdzeniu ścieżek.
"""

from __future__ import annotations

import io
import json
import os
import re
import select
import socket
import stat
import tarfile
import tempfile
import threading
import time
import uuid
from pathlib import Path, PurePosixPath
from typing import Any, Literal

from PIL import Image
from pydantic import Field

from nexus_agent.engine.code_workspaces import PROJECT_DIRECTORY_VARIABLE, account_project
from nexus_agent.programs import catalog as program_catalog
from nexus_agent.tools.base import ToolContext, ToolError, ToolInput, ToolResult, image_preview, registry

#: Katalogi pomijane przy przesyłaniu projektu (zależności i pamięci podręczne — maszyna pobiera
#: własne, a ich kopia byłaby dla innego systemu).
SKIPPED = (".git", "node_modules", ".venv", "venv", "__pycache__", ".dart_tool", ".gradle", ".pnpm-store")
MAX_PROJECT_B = 2 * 1024**3
MAX_RESULTS_B = 2 * 1024**3
MAX_OUTPUT = 8000
MAX_HEADER = 64 * 1024
FORBIDDEN_CHARS = re.compile(r'[\x00-\x1f<>:"|?*\\]')
CONNECTION_TIME_S = 10


class MachineEnvironmentError(ToolError):
    """Odpowiedź usługi stref z odmową albo błędem (opis dla modelu)."""


# --- protokół usługi ---------------------------------------------------------------------------


class _Connection:
    """Jedno żądanie do usługi: nagłówek JSON (+ dane), odpowiedź jako ramki JSON (+ dane)."""

    def __init__(self, ctx: ToolContext) -> None:
        path = ctx.settings.environments_socket
        if not path:
            raise MachineEnvironmentError("Strefy środowisk są wyłączone w konfiguracji tej instalacji.")
        self.ctx = ctx
        self.sock = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        self.sock.settimeout(CONNECTION_TIME_S)
        try:
            self.sock.connect(path)
        except OSError as error:
            self.sock.close()
            raise MachineEnvironmentError(
                "Usługa stref środowisk nie odpowiada — powiedz użytkownikowi, że maszyny (Windows, Android, "
                "Linux) są chwilowo niedostępne po stronie serwera (to awaria, a nie brak Windows)."
            ) from error
        self.sock.setblocking(False)
        self.buffer = b""

    def send(self, header: dict[str, Any], file: Path | None = None) -> None:
        if file is not None:
            header = {**header, "rozmiar": file.stat().st_size}
        self._sendall((json.dumps(header, ensure_ascii=False) + "\n").encode("utf-8"))
        if file is not None:
            with file.open("rb") as source:
                while portion := source.read(1024 * 1024):
                    self._sendall(portion)

    def _sendall(self, data: bytes) -> None:
        view = memoryview(data)
        while view:
            self.ctx.check_cancelled()
            _, ready, _ = select.select([], [self.sock], [], 1.0)
            if ready:
                sent = self.sock.send(view)
                view = view[sent:]

    def _portion(self) -> bytes:
        while True:
            self.ctx.check_cancelled()
            ready, _, _ = select.select([self.sock], [], [], 1.0)
            if ready:
                data = self.sock.recv(1024 * 1024)
                if not data:
                    raise MachineEnvironmentError("Usługa stref zamknęła połączenie przed końcem odpowiedzi.")
                return data

    def _row(self) -> dict[str, Any]:
        while b"\n" not in self.buffer:
            if len(self.buffer) > MAX_HEADER:
                raise MachineEnvironmentError("Nieprawidłowa odpowiedź usługi stref.")
            self.buffer += self._portion()
        row, _, self.buffer = self.buffer.partition(b"\n")
        return json.loads(row)

    def _data(self, ile: int, target: Any) -> None:
        while ile > 0:
            if not self.buffer:
                self.buffer = self._portion()
            portion, self.buffer = self.buffer[:ile], self.buffer[ile:]
            target.write(portion)
            ile -= len(portion)

    def response(self, data_target: Any = None, output: list[str] | None = None) -> dict[str, Any]:
        """Czyta ramki do końca; zwraca wynik albo zgłasza odmowę usługi jako błąd narzędzia."""
        try:
            while True:
                ramka = self._row()
                type_ = ramka.get("typ")
                if type_ == "postep":
                    self.ctx.progress(str(ramka.get("tekst", ""))[:200])
                elif type_ == "wyjscie" and output is not None:
                    text = str(ramka.get("tekst", ""))
                    output.append(text)
                    last = text.strip().splitlines()[-1:] if text.strip() else []
                    if last:
                        self.ctx.progress(last[0][:200])
                elif type_ == "dane":
                    self._data(
                        int(ramka.get("rozmiar", 0)), data_target if data_target is not None else io.BytesIO()
                    )
                elif type_ == "koniec":
                    if not ramka.get("ok"):
                        raise MachineEnvironmentError(str(ramka.get("blad") or "odmowa usługi stref"))
                    result = ramka.get("wynik")
                    return result if isinstance(result, dict) else {"wynik": result}
        finally:
            self.sock.close()


def _task(ctx: ToolContext) -> str:
    conversation = os.environ.get("NEXUS_CONVERSATION_ID", "") or str(ctx.run_id)
    return f"nexus:{ctx.owner_id}:{conversation}"


def _ask(
    ctx: ToolContext,
    header: dict[str, Any],
    file: Path | None = None,
    data_target: Any = None,
    output: list[str] | None = None,
) -> dict[str, Any]:
    connection = _Connection(ctx)
    connection.send({**header, "zadanie": _task(ctx)}, file)
    return connection.response(data_target, output)


# --- projekt i wyniki ----------------------------------------------------------------------------


def project_directory(ctx: ToolContext, name: str) -> Path:
    """Projekt sesji modułu Kod albo projekt konta o podanej nazwie."""
    if name:
        path = account_project(ctx.settings, name, ctx.owner_id)
        if path is None:
            raise ToolError(f"Projekt „{name}” nie istnieje w module Kod.")
        return path
    session = os.environ.get(PROJECT_DIRECTORY_VARIABLE, "")
    if session and Path(session).is_dir():
        return Path(session)
    raise ToolError("Podaj `projekt` — nazwę projektu z modułu Kod (poza sesją Kod projekt nie jest znany).")


def pack_project(directory: Path, archive: Path) -> tuple[int, int]:
    """Zwykłe pliki projektu do tar.gz: bez dowiązań, bez katalogów zależności i bez wyników stref."""
    file_count = byte = 0
    with tarfile.open(archive, "w:gz", compresslevel=3) as tar:
        for root, directories, names in os.walk(directory, followlinks=False):
            relative = os.path.relpath(root, directory)
            directories[:] = sorted(
                k
                for k in directories
                if k not in SKIPPED
                and not os.path.islink(os.path.join(root, k))
                and not (relative == "." and k.startswith("wyniki-"))
                and not FORBIDDEN_CHARS.search(k)
            )
            for name in sorted(names):
                full = os.path.join(root, name)
                description = os.lstat(full)
                if not stat.S_ISREG(description.st_mode) or FORBIDDEN_CHARS.search(name):
                    continue
                byte += description.st_size
                if byte > MAX_PROJECT_B:
                    raise ToolError("Projekt przekracza 2 GB (bez zależności) — maszyna przyjmuje mniejsze.")
                file_count += 1
                info = tar.gettarinfo(full, arcname=os.path.relpath(full, directory))
                info.uid = info.gid = 0
                info.uname = info.gname = ""
                with open(full, "rb", opener=lambda p, f: os.open(p, f | os.O_NOFOLLOW)) as source:
                    tar.addfile(info, source)
    return file_count, byte


def _relative(name: str) -> PurePosixPath:
    parts = [c for c in name.replace("\\", "/").split("/") if c not in ("", ".")]
    if not parts or name.startswith("/") or any(c == ".." or FORBIDDEN_CHARS.search(c) for c in parts):
        raise ToolError(f"Archiwum wyników zawiera niedozwoloną ścieżkę: {name!r}")
    return PurePosixPath(*parts)


def extract_results(archive: Path, target: Path) -> list[str]:
    """Wyniki do ``cel`` (w projekcie): tylko zwykłe pliki i katalogi, bez wyjścia poza ``cel``."""
    if target.is_symlink():
        raise ToolError(f"{target.name} w projekcie jest dowiązaniem — wyników tam nie zapiszę.")
    target.mkdir(exist_ok=True)
    saved: list[str] = []
    with tarfile.open(archive, "r:*") as tar:
        segments = tar.getmembers()
        if sum(max(c.size, 0) for c in segments) > MAX_RESULTS_B:
            raise ToolError("Wyniki przekraczają 2 GB.")
        for segment in segments:
            relative = _relative(segment.name)
            if not (segment.isfile() or segment.isdir()):
                raise ToolError(f"Archiwum wyników zawiera dowiązanie albo plik specjalny: {segment.name!r}")
            destination = target.joinpath(*relative.parts)
            current = target
            for part in relative.parts[:-1]:
                current = current / part
                if current.is_symlink():
                    raise ToolError(f"Dowiązanie na ścieżce wyników: {current.relative_to(target)}")
                current.mkdir(exist_ok=True)
            if segment.isdir():
                if destination.is_symlink():
                    raise ToolError(f"Dowiązanie na ścieżce wyników: {relative}")
                destination.mkdir(exist_ok=True)
                continue
            if destination.is_symlink():
                raise ToolError(f"Dowiązanie na ścieżce wyników: {relative}")
            if destination.is_file():
                destination.unlink()
            source = tar.extractfile(segment)
            if source is None:
                continue
            descriptor = os.open(destination, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o664)
            with os.fdopen(descriptor, "wb") as file:
                while portion := source.read(1024 * 1024):
                    file.write(portion)
            saved.append(str(relative))
    return saved


def _save_in_project(directory: Path, relative: str, data: bytes) -> str | None:
    """Zapis pliku (zrzut, dziennik) w ``wyniki-<strefa>/`` projektu; dowiązania przerywają zapis."""
    path = directory
    parts = PurePosixPath(relative).parts
    for part in parts[:-1]:
        path = path / part
        if path.is_symlink():
            return None
        path.mkdir(exist_ok=True)
    file = path / parts[-1]
    try:
        descriptor = os.open(file, os.O_WRONLY | os.O_CREAT | os.O_TRUNC | os.O_NOFOLLOW, 0o664)
    except OSError:
        return None
    with os.fdopen(descriptor, "wb") as write:
        write.write(data)
    return relative


# --- narzędzie ---------------------------------------------------------------------------------


#: Katalog pracy w maszynie każdej strefy (projekt po ``przeslij``) i location programów.
WORK_DIRECTORY = {"windows": "C:\\praca", "linux": "/home/danaco/praca", "android": "przesłane (wejscie/)"}
SYSTEM_NAME = {"windows": "Windows", "android": "Android", "linux": "Linux"}


#: Operacje, które nie wchodzą na maszynę — dozwolone przed pobraniem instrukcji maszyny.
WITHOUT_INPUT = frozenset({"stan", "wykaz", "instrukcja"})
MAX_INSTRUCTIONS = 40_000

#: Maszyny, których instrukcję agent pobrał w danym zadaniu: identyfikator przebiegu → strefy. Serwer
#: narzędzi to jeden proces na zadanie, jak przy obowiązku opisu programów (``tools.programy``).
_KNOWN: dict[uuid.UUID, set[str]] = {}
_KNOWN_LOCK = threading.Lock()


def mark_known(run_id: uuid.UUID, zone: str) -> None:
    with _KNOWN_LOCK:
        _KNOWN.setdefault(run_id, set()).add(zone)


def known(run_id: uuid.UUID) -> frozenset[str]:
    with _KNOWN_LOCK:
        return frozenset(_KNOWN.get(run_id, ()))


class EnvironmentInput(ToolInput):
    operation: Literal[
        "stan",
        "wykaz",
        "instrukcja",
        "start",
        "przeslij",
        "przeslij_program",
        "polecenie",
        "pobierz",
        "ekran",
        "sterowanie",
        "instaluj",
        "uruchom",
        "dziennik",
        "ui",
        "koniec",
    ] = Field(
        description="stan — strefa, gniazda, kolejka; wykaz — programy w systemie maszyny i czego brakuje, "
        "dostęp i limity; instrukcja — instrukcja pracy w maszynie (obowiązkowa w zadaniu przed start "
        "i każdą "
        "operacją poza stan, wykaz, instrukcja); start — sesja z czystego systemu (czeka w kolejce, "
        "gdy zajęte); przeslij — projekt (albo wskazane `sciezki` projektu) do maszyny; przeslij_program — "
        "program z katalogu programów serwera do maszyny (przeróbki programów tylko tam); polecenie — "
        "PowerShell (windows), bash (linux) albo powłoka urządzenia (android); pobierz — wyniki do "
        "wyniki-<strefa>/ w projekcie; ekran — zrzut ekranu (windows, android); sterowanie — dotyk, mysz, "
        "klawiatura; instaluj, uruchom, dziennik (logcat), ui (drzewo interfejsu) — android; koniec — "
        "maszyna i wszystko w niej znika (zawsze na końcu pracy)."
    )
    zone: Literal["windows", "android", "linux"] = Field(
        "windows",
        description="System: windows (Windows 11), android (emulator Android 15, Google APIs, "
        "bez Sklepu Play), linux (Debian 13, sudo, bez grafiki).",
    )
    profile: Literal["", "telefon", "tablet"] = Field(
        "", description="android, start: telefon (1080×2400, domyślnie) albo tablet (1600×2560)."
    )
    project: str = Field(
        "",
        description="Nazwa projektu z modułu Kod (przeslij, pobierz). "
        "W sesji Kod pomiń — to bieżący projekt.",
    )
    command: str = Field(
        "",
        description='operacja polecenie: windows — PowerShell w C:\\praca (np. "dotnet build -c Release"); '
        "linux — bash w /home/danaco/praca (sudo bez hasła, apt działa); android — powłoka urządzenia "
        '(np. "am instrument -w pl.firma.app.test/androidx.test.runner.AndroidJUnitRunner"). Kod wyjścia '
        "wraca w wyniku.",
    )
    time_s: int = Field(1800, ge=10, le=7200, description="Limit czasu polecenia w sekundach (do 7200).")
    desktop: bool = Field(
        False,
        description="windows: true = uruchom w sesji pulpitu (program z oknem do testu interfejsu); wraca od "
        "razu, wyjście programu w .srodowisko\\<nazwa>.log w C:\\praca.",
    )
    paths: list[str] = Field(
        default_factory=list,
        description="pobierz: ścieżki wyników — windows i linux względem katalogu pracy, z * w nazwie "
        '(np. ["bin/Release/net10.0/publish", "*.msi"]); android — w urządzeniu (np. '
        '["/sdcard/Download/raport.txt", "/sdcard/Pictures/*"]). przeslij: zamiast całego projektu tylko '
        'te ścieżki projektu (np. ["build/app/outputs/flutter-apk/app-release.apk"]).',
    )
    replace: bool = Field(
        False, description="przeslij: true = katalog pracy staje się dokładną kopią projektu (usuwa resztę)."
    )
    program: str = Field(
        "",
        description="przeslij_program: program z katalogu programów serwera — ścieżka (np. kod/bundletool) "
        "albo nazwa polecenia (np. scrcpy). Trafia do maszyny (linux: /home/danaco/programy/<nazwa>, "
        "windows: C:\\praca\\programy\\<nazwa>, android: /data/local/tmp/programy/<nazwa>); tam go "
        "przerabiasz i budujesz.",
    )
    file: str = Field(
        "", description="android, instaluj: .apk albo .aab z przesłanych (ścieżka jak w projekcie)."
    )
    package: str = Field("", description="android: pakiet aplikacji (uruchom, dziennik), np. pl.firma.app.")
    activity: str = Field("", description="android, uruchom: aktywność (domyślnie aktywność startowa).")
    lines: int = Field(500, ge=10, le=5000, description="android, dziennik: ile ostatnich wierszy logcat.")
    filter_: str = Field("", description='android, dziennik: filtr logcat, np. "flutter:V *:S".')
    actions: list[dict[str, Any]] = Field(
        default_factory=list,
        description='sterowanie, po kolei: {"klik": [x, y]}, {"podwojny": [x, y]}, {"czekaj": 1.5}, '
        '{"klawisz": "enter"|"tab"|…}; windows: {"prawy": [x, y]}, {"ruch": [x, y]}, {"pisz": "ASCII"}, '
        '{"wklej": "dowolny tekst"} (przez schowek), klawisze "ctrl-a", "alt-f4"; '
        'android: {"dlugi": [x, y]}, {"przesun": {"od": [x, y], "do": [x, y], "ms": 300}}, '
        '{"pisz": "ASCII"}, klawisze "wstecz", "home", "enter", "del". Po akcjach wraca zrzut ekranu.',
    )
    wait_s: int = Field(
        900, ge=0, le=3600, description="start: ile czekać w kolejce, gdy wszystkie maszyny strefy są zajęte."
    )


DESCRIPTION = """Prawdziwe systemy do budowy i testów aplikacji, każdy jako jednorazowa maszyna (wykaz maszyn
z jednym zdaniem opisu jest w instrukcji serwera narzędzi):
• windows — Windows 11 do aplikacji .NET (WPF, WinForms, WinUI 3, MAUI-Windows), Electron, Python, Rust
i instalatorów MSI/NSIS. Windows jest dostępny — nigdy nie mów, że brak środowiska Windows.
• android — emulator Android 15 (API 35, Google APIs, bez Sklepu Play), profil telefon albo tablet:
instaluj APK/AAB (bundletool), uruchom, ekran, sterowanie (dotyk, przesunięcie, tekst, klawisze),
ui (drzewo interfejsu z punktami do kliknięcia), dziennik (logcat), polecenie (powłoka urządzenia,
np. am instrument). APK budujesz na serwerze (run_program: flutter build apk, gradle), przesyłasz
operacją przeslij ze `sciezki`, potem instaluj.
• linux — Debian 13 z narzędziami budowy, sudo bez hasła i internetem, bez grafiki.
Co dokładnie jest w systemie maszyny i czego brakuje: operacja wykaz. Przed wejściem na maszynę
obowiązkowo operacja instrukcja dla tej strefy (raz w zadaniu) — bez niej start i dalsze operacje
są odrzucane. Kolejność: instrukcja → start → przeslij → polecenie / instaluj / uruchom → ekran /
sterowanie → pobierz → koniec.
Każda sesja startuje z czystego systemu (Android i Linux ok. 10 s, Windows ok. 20 s) i po końcu znika
cała — czego nie pobierzesz, przepada. Strefa ma dwie maszyny i kolejkę: gdy obie pracują, start czeka.
Programu z katalogu programów serwera nigdy nie zmieniasz na miejscu: gdy projekt wymaga przeróbki
programu (łatka, przebudowa, inna wersja), przeslij_program kopiuje go do maszyny i tam go zmieniasz."""


def pack_chosen(directory: Path, paths: list[str], archive: Path) -> tuple[int, int]:
    """Wskazane pliki i katalogi projektu (ścieżki względne) do tar.gz — bez dowiązań."""
    file_count = byte = 0
    with tarfile.open(archive, "w:gz", compresslevel=3) as tar:
        for text in paths:
            relative = _relative(text)
            full = directory.joinpath(*relative.parts)
            current = directory
            for part in relative.parts:
                current = current / part
                if current.is_symlink():
                    raise ToolError(f"Dowiązanie w ścieżce {text} — nie przesyłam.")
            if not full.exists():
                raise ToolError(f"Nie ma {text} w projekcie.")
            candidates = [full] if full.is_file() else sorted(p for p in full.rglob("*") if p.is_file())
            for file in candidates:
                if file.is_symlink() or not file.is_file():
                    continue
                byte += file.stat().st_size
                if byte > MAX_PROJECT_B:
                    raise ToolError("Przesyłane pliki przekraczają 2 GB.")
                file_count += 1
                info = tar.gettarinfo(file, arcname=str(file.relative_to(directory)))
                info.uid = info.gid = 0
                info.uname = info.gname = ""
                with open(file, "rb", opener=lambda p, f: os.open(p, f | os.O_NOFOLLOW)) as source:
                    tar.addfile(info, source)
    return file_count, byte


def _screen(
    ctx: ToolContext, args: EnvironmentInput, database: dict[str, Any], result_data: dict[str, Any]
) -> ToolResult:
    buffer = io.BytesIO()
    _ask(ctx, {**database, "op": "ekran"}, data_target=buffer)
    png = buffer.getvalue()
    try:
        image = Image.open(io.BytesIO(png))
        width, height = image.size
        preview = image_preview(image)
    except OSError as error:
        raise ToolError("Zrzut ekranu jest nieczytelny.") from error
    project = _optional_project(ctx, args.project)
    write = None
    if project is not None:
        write = _save_in_project(
            project, f"wyniki-{args.zone}/ekrany/ekran-{time.strftime('%Y%m%d-%H%M%S')}.png", png
        )
    return ToolResult(
        data={
            **result_data,
            "ekran": {"szerokosc": width, "wysokosc": height},
            "zrzut_w_projekcie": write,
        },
        summary=f"Zrzut ekranu {SYSTEM_NAME[args.zone]} {width}×{height}",
        images=[preview],
    )


@registry.register("srodowisko", DESCRIPTION, EnvironmentInput)
def srodowisko(ctx: ToolContext, args: EnvironmentInput) -> ToolResult:  # noqa: C901
    if ctx.guest:
        raise ToolError(
            "Maszyny Windows, Android i Linux są dostępne w planach z subskrypcją, nie na koncie próbnym."
        )
    database = {"strefa": args.zone}
    op = args.operation
    system = SYSTEM_NAME[args.zone]
    if op == "wykaz":
        list_ = program_catalog.machine_list(args.zone)
        if list_ is None:
            raise ToolError(f"Nie ma wykazu maszyny {args.zone} na tym serwerze.")
        return ToolResult(data=list_, summary=f"Wykaz maszyny {system} ({list_['system']})")
    if op == "instrukcja":
        id_, content = program_catalog.machine_instructions(args.zone)
        if not id_:
            raise ToolError(f"Nie ma instrukcji maszyny {args.zone} na tym serwerze.")
        mark_known(ctx.run_id, args.zone)
        data = {"strefa": args.zone, "instrukcja": id_, "tresc": content[:MAX_INSTRUCTIONS]}
        if len(content) > MAX_INSTRUCTIONS:
            data["ucieto"] = f"instrukcja ma {len(content)} znaków; pokazano pierwsze {MAX_INSTRUCTIONS}"
        return ToolResult(data=data, summary=f"Instrukcja maszyny {system}")
    if op not in WITHOUT_INPUT and args.zone not in known(ctx.run_id):
        raise ToolError(
            "Najpierw pobierz instrukcję maszyny: "
            f"srodowisko(operacja='instrukcja', strefa='{args.zone}'). "
            "Instrukcję maszyny pobierasz obowiązkowo w zadaniu przed wejściem na nią; potem ponów operację."
        )
    if op in ("instaluj", "uruchom", "dziennik", "ui") and args.zone != "android":
        raise ToolError(f"Operacja {op} dotyczy strefy android.")
    if op == "stan":
        result = _ask(ctx, {**database, "op": "stan"})
        return ToolResult(
            data=_without_paths(result),
            summary=f"Strefa {args.zone}: zajęte maszyny {len(result.get('sesje') or [])}"
            f" z {result.get('gniazda', 1)}",
        )
    if op == "start":
        result = _ask(ctx, {**database, "op": "start", "czekaj_s": args.wait_s, "profil": args.profile})
        data = {**_without_paths(result)}
        if args.zone in ("windows", "linux"):
            data["katalog_pracy"] = WORK_DIRECTORY[args.zone]
        return ToolResult(
            data=data, summary=f"{system} gotowy ({result.get('start_s', '?')} s) — sesja z czystego wzorca"
        )
    if op == "koniec":
        result = _ask(ctx, {**database, "op": "koniec"})
        return ToolResult(data=result, summary="Sesja zakończona — maszyna i jej dane usunięte")
    if op == "przeslij":
        directory = project_directory(ctx, args.project)
        with tempfile.TemporaryDirectory(dir=ctx.work_dir) as tmp:
            archive = Path(tmp) / "projekt.tar.gz"
            if args.paths:
                file_count, byte = pack_chosen(directory, args.paths, archive)
            else:
                file_count, byte = pack_project(directory, archive)
            ctx.progress(f"Przesyłam {file_count} plików ({byte // 1024} KB)")
            result = _ask(ctx, {**database, "op": "przeslij", "zastap": args.replace}, file=archive)
        return ToolResult(
            data={**result, "pominiete_katalogi": [] if args.paths else list(SKIPPED)},
            summary=f"Przesłano {result.get('plikow')} plików do {WORK_DIRECTORY[args.zone]}",
        )
    if op == "przeslij_program":
        if not args.program.strip():
            raise ToolError("Podaj `program` (np. kod/bundletool albo nazwę polecenia).")
        result = _ask(ctx, {**database, "op": "przeslij-program", "program": args.program})
        location = result.get("w_maszynie") or result.get("w_urzadzeniu")
        return ToolResult(data=result, summary=f"Program {result.get('program')} w maszynie: {location}")
    if op == "polecenie":
        if not args.command.strip():
            raise ToolError("Podaj `polecenie`.")
        output: list[str] = []
        result = _ask(
            ctx,
            {
                **database,
                "op": "polecenie",
                "polecenie": args.command,
                "czas_s": args.time_s,
                "pulpit": args.desktop,
            },
            output=output,
        )
        text = "".join(output)
        data: dict[str, Any] = {**result}
        if len(text) > MAX_OUTPUT:
            data["wyjscie"] = "…" + text[-MAX_OUTPUT:]
            data["wyjscie_skrocone"] = True
        else:
            data["wyjscie"] = text
        project = _optional_project(ctx, args.project)
        if project is not None and text:
            write = _save_in_project(
                project,
                f"wyniki-{args.zone}/dzienniki/polecenie-{time.strftime('%Y%m%d-%H%M%S')}.log",
                text.encode(),
            )
            if write:
                data["dziennik_w_projekcie"] = write
        code = result.get("kod")
        return ToolResult(
            data=data,
            summary="Uruchomione na pulpicie" if args.desktop else f"Polecenie zakończone, kod {code}",
        )
    if op == "pobierz":
        if not args.paths:
            raise ToolError("Podaj `sciezki` wyników.")
        directory = project_directory(ctx, args.project)
        with tempfile.TemporaryDirectory(dir=ctx.work_dir) as tmp:
            archive = Path(tmp) / "wyniki.tar.gz"
            with archive.open("wb") as file:
                result = _ask(ctx, {**database, "op": "pobierz", "sciezki": args.paths}, data_target=file)
            saved = extract_results(archive, directory / f"wyniki-{args.zone}")
        return ToolResult(
            data={**result, "katalog_w_projekcie": f"wyniki-{args.zone}", "pliki": saved[:200]},
            summary=f"Pobrano {len(saved)} plików do wyniki-{args.zone}/",
        )
    if op == "ekran":
        return _screen(ctx, args, database, {})
    if op == "sterowanie":
        if not args.actions:
            raise ToolError("Podaj `akcje` sterowania.")
        result_data = _ask(ctx, {**database, "op": "sterowanie", "akcje": args.actions})
        time.sleep(0.7)
        return _screen(ctx, args, database, result_data)
    if op == "instaluj":
        if not args.file.strip():
            raise ToolError("Podaj `plik` (.apk albo .aab z przesłanych).")
        result = _ask(ctx, {**database, "op": "instaluj", "plik": args.file})
        return ToolResult(data=result, summary=f"Zainstalowano {result.get('pakiet') or args.file}")
    if op == "uruchom":
        result = _ask(ctx, {**database, "op": "uruchom", "pakiet": args.package, "aktywnosc": args.activity})
        time.sleep(1.5)
        return _screen(ctx, args, database, result)
    if op == "dziennik":
        result = _ask(
            ctx,
            {
                **database,
                "op": "dziennik",
                "pakiet": args.package,
                "linie": args.lines,
                "filtr": args.filter_,
            },
        )
        text = str(result.get("dziennik") or "")
        project = _optional_project(ctx, args.project)
        if project is not None and text:
            write = _save_in_project(
                project,
                f"wyniki-android/dzienniki/logcat-{time.strftime('%Y%m%d-%H%M%S')}.log",
                text.encode(),
            )
            result["dziennik_w_projekcie"] = write
        if len(text) > MAX_OUTPUT:
            result["dziennik"] = "…" + text[-MAX_OUTPUT:]
        return ToolResult(
            data=result,
            summary=f"logcat: {result.get('linii')} wierszy"
            + (", są awarie" if result.get("awarie") else ""),
        )
    if op == "ui":
        result = _ask(ctx, {**database, "op": "ui"})
        return ToolResult(data=result, summary=f"Drzewo interfejsu: {result.get('liczba')} elementów")
    raise ToolError(f"Nieznana operacja {op}.")


def _optional_project(ctx: ToolContext, name: str) -> Path | None:
    try:
        return project_directory(ctx, name)
    except ToolError:
        return None


def _without_paths(result: dict[str, Any]) -> dict[str, Any]:
    """Opis strefy dla modelu bez ścieżek serwera i bez cudzych identyfikatorów zadań."""
    clean = {k: v for k, v in result.items() if k not in ("katalog", "migawki")}
    session = clean.get("sesja")
    if isinstance(session, dict):
        clean["sesja"] = {k: v for k, v in session.items() if k not in ("zadanie", "konto")}
    if isinstance(clean.get("sesje"), list):
        clean["sesje"] = [
            {k: v for k, v in s.items() if k not in ("zadanie", "konto")}
            for s in clean["sesje"]
            if isinstance(s, dict)
        ]
    if isinstance(clean.get("kolejka"), list):
        clean["kolejka"] = len(clean["kolejka"])
    return clean
