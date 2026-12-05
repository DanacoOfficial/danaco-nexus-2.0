# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/agent-domain/src/nexus_agent/tools/environment_connection.py
# Responsibility:   Implements environment_connection.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl

"""Połączenie z usługą stref środowisk, przesyłanie projektu i odbiór wyników."""

from __future__ import annotations

import io
import json
import os
import re
import select
import socket
import stat
import tarfile
from pathlib import Path, PurePosixPath
from typing import Any

from nexus_agent.engine.code_workspaces import (
    PROJECT_DIRECTORY_VARIABLE,
    account_project,
)
from nexus_agent.tools.base import (
    ToolContext,
    ToolError,
)

#: Katalogi pomijane przy przesyłaniu projektu (zależności i pamięci podręczne — maszyna pobiera
#: własne, a ich kopia byłaby dla innego systemu).
SKIPPED = (
    ".git",
    "node_modules",
    ".venv",
    "venv",
    "__pycache__",
    ".dart_tool",
    ".gradle",
    ".pnpm-store",
)


MAX_PROJECT_B = 2 * 1024**3


MAX_RESULTS_B = 2 * 1024**3


MAX_OUTPUT = 8000


MAX_HEADER = 64 * 1024


FORBIDDEN_CHARS = re.compile(r'[\x00-\x1f<>:"|?*\\]')


CONNECTION_TIME_S = 10


class MachineEnvironmentError(ToolError):
    """Wyjątek oznacza odpowiedź usługi stref z odmową albo błędem (opis dla modelu)."""


class _Connection:
    """Funkcja wysyła jedno żądanie do usługi: nagłówek JSON (+ dane), odpowiedź przychodzi jako
    ramki JSON (+ dane)."""

    def __init__(self, ctx: ToolContext) -> None:
        path = ctx.settings.environments_socket
        if not path:
            raise MachineEnvironmentError(
                "Strefy środowisk są wyłączone w konfiguracji tej instalacji."
            )
        self.ctx = ctx
        self.sock = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        self.sock.settimeout(CONNECTION_TIME_S)
        try:
            self.sock.connect(path)
        except OSError as error:
            self.sock.close()
            raise MachineEnvironmentError(
                "Usługa stref środowisk nie odpowiada — powiedz użytkownikowi, że maszyny \
(Windows, Android, "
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
                    raise MachineEnvironmentError(
                        "Usługa stref zamknęła połączenie przed końcem odpowiedzi."
                    )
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
                        int(ramka.get("rozmiar", 0)),
                        data_target if data_target is not None else io.BytesIO(),
                    )
                elif type_ == "koniec":
                    if not ramka.get("ok"):
                        raise MachineEnvironmentError(
                            str(ramka.get("blad") or "odmowa usługi stref")
                        )
                    result = ramka.get("wynik")
                    return result if isinstance(result, dict) else {"wynik": result}
        finally:
            self.sock.close()


def _task(ctx: ToolContext) -> str:
    conversation = os.environ.get("DANACO_NEXUS_2_CONVERSATION_ID", "") or str(ctx.run_id)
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
    raise ToolError(
        "Podaj `projekt` — nazwę projektu z modułu Kod (poza sesją Kod projekt nie jest znany)."
    )


def pack_project(directory: Path, archive: Path) -> tuple[int, int]:
    """Funkcja pakuje do tar.gz zwykłe pliki projektu: bez dowiązań, bez katalogów zależności i bez
    wyników stref."""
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
                    raise ToolError(
                        "Projekt przekracza 2 GB (bez zależności) — maszyna przyjmuje mniejsze."
                    )
                file_count += 1
                info = tar.gettarinfo(full, arcname=os.path.relpath(full, directory))
                info.uid = info.gid = 0
                info.uname = info.gname = ""
                with open(full, "rb", opener=lambda p, f: os.open(p, f | os.O_NOFOLLOW)) as source:
                    tar.addfile(info, source)
    return file_count, byte


def _relative(name: str) -> PurePosixPath:
    parts = [c for c in name.replace("\\", "/").split("/") if c not in ("", ".")]
    if (
        not parts
        or name.startswith("/")
        or any(c == ".." or FORBIDDEN_CHARS.search(c) for c in parts)
    ):
        raise ToolError(f"Archiwum wyników zawiera niedozwoloną ścieżkę: {name!r}")
    return PurePosixPath(*parts)


def extract_results(archive: Path, target: Path) -> list[str]:
    """Funkcja rozpakowuje wyniki do ``cel`` (w projekcie): tylko zwykłe pliki i katalogi, bez
    wyjścia poza ``cel``."""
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
                raise ToolError(
                    f"Archiwum wyników zawiera dowiązanie albo plik specjalny: {segment.name!r}"
                )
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
            descriptor = os.open(
                destination, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o664
            )
            with os.fdopen(descriptor, "wb") as file:
                while portion := source.read(1024 * 1024):
                    file.write(portion)
            saved.append(str(relative))
    return saved


def _save_in_project(directory: Path, relative: str, data: bytes) -> str | None:
    """Zapis pliku (zrzut, dziennik) w ``wyniki-<strefa>/`` projektu; dowiązania
    przerywają zapis."""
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


def pack_chosen(directory: Path, paths: list[str], archive: Path) -> tuple[int, int]:
    """Funkcja pakuje do tar.gz wskazane pliki i katalogi projektu (ścieżki względne) — bez
    dowiązań."""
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
            candidates = (
                [full] if full.is_file() else sorted(p for p in full.rglob("*") if p.is_file())
            )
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

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
