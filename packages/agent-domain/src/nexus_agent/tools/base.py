# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/agent-domain/src/nexus_agent/tools/base.py
# Responsibility:   Implements base.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl

"""Szkielet narzędzi agenta: kontekst wykonania, wynik, rejestr.

Każde narzędzie deklaruje model wejścia (pydantic), z którego powstaje
schemat JSON przekazywany do Claude, oraz funkcję wykonującą pracę
synchronicznie (w wątku puli). Pliki są wskazywane identyfikatorami;
narzędzie nigdy nie przyjmuje ścieżek z zewnątrz.
"""

from __future__ import annotations

import io
import os
import shutil
import signal
import subprocess
import tempfile
import threading
import uuid
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from PIL import Image
from pydantic import BaseModel, ConfigDict, ValidationError

from nexus_agent.config import Settings
from nexus_agent.db import ADMIN_OWNER

PREVIEW_MAX_SIDE = 1280
PREVIEW_MAX_IMAGES = 6
MAX_TEXT_RESULT = 60_000


class ToolError(Exception):
    """Wyjątek oznacza błąd narzędzia opisany dla modelu (zwracany jako ``is_error``)."""


class ToolCancelled(Exception):
    """Wyjątek oznacza zadanie anulowane przez użytkownika."""


class ToolInput(BaseModel):
    """Klasa jest bazowym modelem wejścia narzędzia (bez pól nadmiarowych)."""

    model_config = ConfigDict(extra="forbid")


@dataclass(slots=True)
class FileRef:
    """Klasa opisuje plik dostępny dla narzędzia."""

    id: uuid.UUID
    name: str
    mime: str
    size: int
    path: Path
    meta: dict[str, Any] = field(default_factory=dict)

    @property
    def suffix(self) -> str:
        """Metoda zwraca rozszerzenie nazwy pliku (małe litery)."""
        return Path(self.name).suffix.lower()


@dataclass(slots=True)
class OutputFile:
    """Klasa opisuje plik wynikowy przygotowany przez narzędzie (jeszcze poza magazynem)."""

    path: Path
    name: str
    description: str = ""


@dataclass(slots=True)
class ToolResult:
    """Klasa przechowuje wynik narzędzia: dane dla modelu, podglądy obrazów i pliki wynikowe."""

    data: dict[str, Any] | str
    summary: str
    images: list[bytes] = field(default_factory=list)
    files: list[OutputFile] = field(default_factory=list)


class ToolContext:
    """Klasa przechowuje środowisko wykonania narzędzia w ramach jednego przebiegu agenta."""

    def __init__(
        self,
        settings: Settings,
        run_id: uuid.UUID,
        resolve_file: Callable[[uuid.UUID], FileRef],
        cancel: threading.Event,
        progress: Callable[[str], None],
        mark_indexed: Callable[[uuid.UUID], None] | None = None,
        owner_id: uuid.UUID | None = None,
        event: Callable[[str, dict[str, Any]], None] | None = None,
        check_publications: Callable[[str], None] | None = None,
        guest: bool = False,
        description_before_use: bool = False,
    ) -> None:
        self.settings = settings
        # Agent w rozmowie uruchamia program dopiero po pobraniu jego opisu podczas zadania
        # (``tools.programy``). Moduły okna i zadania w tle wołają programy same, bez modelu.
        self.description_before_use = description_before_use
        # Konto próbne bez rejestracji: narzędzia zarezerwowane dla planów z subskrypcją
        # (na przykład przeglądarka agenta) odmawiają od razu. Flagę podaje serwer MCP z ustawienia
        # runnera, który ustalił ją raz na przebieg.
        self.guest = guest
        self.run_id = run_id
        # Konto, w którego przestrzeni pracuje narzędzie: skrzynka pocztowa, chmura
        # i baza wiedzy należą do konta użytkownika, nie do serwera.
        self.owner_id = owner_id or ADMIN_OWNER
        self._resolve_file = resolve_file
        self.cancel = cancel
        self._progress = progress
        self._mark_indexed = mark_indexed
        self._event = event
        # Kontrola limitu publikacji stron planu konta (``platnosci.publikacja``); podaje ją
        # serwer MCP, który ma bazę danych. Bez niej (testy, moduły okna) kontroli nie ma tutaj —
        # i tak wykonuje ją trasa publikacji.
        self._check_publications = check_publications
        settings.work_dir.mkdir(parents=True, exist_ok=True)
        self.work_dir = Path(
            tempfile.mkdtemp(prefix=f"run_{run_id.hex[:8]}_", dir=settings.work_dir)
        )

    def file(self, file_id: str) -> FileRef:
        """Metoda zwraca plik rozmowy o podanym identyfikatorze."""
        try:
            parsed = uuid.UUID(str(file_id))
        except ValueError as error:
            raise ToolError(f"Nieprawidłowy identyfikator pliku: {file_id}") from error
        return self._resolve_file(parsed)

    def output_path(self, name: str) -> Path:
        """Metoda zwraca ścieżkę nowego pliku wynikowego w katalogu roboczym przebiegu."""
        directory = Path(tempfile.mkdtemp(dir=self.work_dir))
        return directory / name

    def progress(self, message: str) -> None:
        """Przekazuje do interfejsu krótki komunikat o postępie."""
        self._progress(message)

    def report(self, type_: str, data: dict[str, Any]) -> bool:
        """Metoda wysyła zdarzenie przebiegu dla okna rozmowy (na przykład prośba o zaznaczenie);
        ``False``
        poza rozmową."""
        if self._event is None:
            return False
        self._event(type_, data)
        return True

    def check_publications(self, address: str) -> None:
        """Czy plan konta pozwala opublikować stronę; ponad limit — ``PublicationLimitExceeded``."""
        if self._check_publications is not None:
            self._check_publications(address)

    def mark_indexed(self, file_id: uuid.UUID) -> None:
        """Odnotowuje zaindeksowanie pliku w bazie wiedzy."""
        if self._mark_indexed is not None:
            self._mark_indexed(file_id)

    def check_cancelled(self) -> None:
        """Przerywa pracę, gdy użytkownik anulował zadanie."""
        if self.cancel.is_set():
            raise ToolCancelled

    def run_command(
        self,
        arguments: list[str],
        timeout: int = 600,
        cwd: Path | None = None,
        env: dict[str, str] | None = None,
        accepted_codes: tuple[int, ...] = (0,),
    ) -> subprocess.CompletedProcess[str]:
        """Uruchamia program zewnętrzny (bez powłoki) z limitem czasu.

        Proces jest przerywany także po anulowaniu zadania — razem z procesami, które
        uruchomił: nakładka ``danaco-*`` to skrypt, a model liczy jej proces potomny
        (``sd-cli``, ``ace-synth``). ``accepted_codes`` to kody wyjścia, które nie są
        błędem — programy kontrolne zwracają na przykład 2, gdy raport ma uwagi, a plik powstał.
        """
        self.check_cancelled()
        executable = shutil.which(arguments[0]) or arguments[0]
        process = subprocess.Popen(
            [executable, *arguments[1:]],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            cwd=cwd,
            env=env,
            encoding="utf-8",
            errors="replace",
            # Własna grupa procesów: przerwanie trafia też do potomków programu.
            start_new_session=True,
        )
        waited = 0.0
        while True:
            try:
                stdout, stderr = process.communicate(timeout=1.0)
                break
            except subprocess.TimeoutExpired:
                waited += 1.0
                if self.cancel.is_set() or waited >= timeout:
                    # Sam ``process.kill()`` zostawiał potomka przy życiu: 12 GB modelu liczyło
                    # dalej, a kolejka ciężkich modeli wpuszczała już następne zlecenie.
                    try:
                        os.killpg(process.pid, signal.SIGKILL)
                    except ProcessLookupError:
                        pass
                    process.communicate()
                    if self.cancel.is_set():
                        raise ToolCancelled from None
                    raise ToolError(
                        f"Program {arguments[0]} przekroczył limit czasu {timeout} s."
                    ) from None
        result = subprocess.CompletedProcess(arguments, process.returncode, stdout, stderr)
        if result.returncode not in accepted_codes:
            tail = (stderr or stdout or "").strip()[-1500:]
            raise ToolError(
                f"Program {arguments[0]} zakończył się błędem ({result.returncode}): {tail}"
            )
        return result

    def cleanup(self) -> None:
        """Usuwa katalog roboczy przebiegu."""
        shutil.rmtree(self.work_dir, ignore_errors=True)


ToolHandler = Callable[[ToolContext, Any], ToolResult]


@dataclass(slots=True)
class Tool:
    """Klasa opisuje definicję narzędzia."""

    name: str
    description: str
    input_model: type[ToolInput]
    handler: ToolHandler

    def definition(self) -> dict[str, Any]:
        """Klasa opisuje definicję narzędzia (nazwa, opis, schemat JSON parametrów)."""
        return {
            "name": self.name,
            "description": self.description,
            "input_schema": clean_schema(self.input_model.model_json_schema()),
        }

    def parse(self, raw: Any) -> ToolInput:
        """Waliduje wejście (przy strumieniowaniu wejścia API go nie sprawdza)."""
        if not isinstance(raw, dict):
            raise ToolError("Wejście narzędzia musi być obiektem JSON.")
        try:
            return self.input_model.model_validate(raw)
        except ValidationError as error:
            details = "; ".join(
                f"{'.'.join(str(p) for p in item['loc'])}: {item['msg']}"
                for item in error.errors()[:8]
            )
            raise ToolError(f"Nieprawidłowe parametry narzędzia: {details}") from error


def clean_schema(schema: dict[str, Any]) -> dict[str, Any]:
    """Usuwa ze schematu pydantic pola nieistotne dla modelu (tytuły)."""
    if isinstance(schema, dict):
        return {key: clean_schema(value) for key, value in schema.items() if key != "title"}
    if isinstance(schema, list):
        return [clean_schema(item) for item in schema]  # type: ignore[return-value]
    return schema


class ToolRegistry:
    """Klasa przechowuje zbiór narzędzi w stałej kolejności (stabilny prefiks pamięci
    podręcznej)."""

    def __init__(self) -> None:
        self._tools: dict[str, Tool] = {}
        self._hidden: frozenset[str] = frozenset()

    def hide_from_agent(self, names: frozenset[str]) -> None:
        """Narzędzia, których agent nie widzi ani nie wywołuje
        (``nexus.tools.UKRYTE_PRZED_AGENTEM``).

        Zostają w rejestrze dla modułów okna i pokazu dla gości, które wołają je wprost.
        """
        unknown = sorted(names - set(self._tools))
        if unknown:
            raise ValueError(f"Nieznane narzędzia do ukrycia: {', '.join(unknown)}")
        self._hidden = names

    def for_agent(self, name: str) -> bool:
        """Czy agent widzi narzędzie i może je wywołać."""
        return name in self._tools and name not in self._hidden

    def agent_names(self) -> list[str]:
        """Funkcja zwraca nazwy narzędzi agenta (bez ukrytych)."""
        return sorted(name for name in self._tools if name not in self._hidden)

    def register(
        self, name: str, description: str, input_model: type[ToolInput]
    ) -> Callable[[ToolHandler], ToolHandler]:
        """Dekorator rejestruje funkcję jako narzędzie."""

        def decorator(handler: ToolHandler) -> ToolHandler:
            if name in self._tools:
                raise ValueError(f"Narzędzie {name} jest już zarejestrowane.")
            self._tools[name] = Tool(name, description.strip(), input_model, handler)
            return handler

        return decorator

    def get(self, name: str) -> Tool:
        """Narzędzie o podanej nazwie."""
        tool = self._tools.get(name)
        if tool is None:
            raise ToolError(f"Nieznane narzędzie: {name}")
        return tool

    def names(self) -> list[str]:
        """Funkcja zwraca nazwy narzędzi."""
        return sorted(self._tools)

    def definitions(self, for_agent: bool = False) -> list[dict[str, Any]]:
        """Definicje narzędzi posortowane po nazwie; ``dla_agenta`` pomija ukryte."""
        names = self.agent_names() if for_agent else sorted(self._tools)
        return [self._tools[name].definition() for name in names]


registry = ToolRegistry()


def image_preview(image: Image.Image, max_side: int = PREVIEW_MAX_SIDE) -> bytes:
    """Funkcja zwraca podgląd obrazu w formacie JPEG dla modelu."""
    preview = image.copy()
    if preview.mode not in ("RGB", "L"):
        preview = preview.convert("RGB")
    preview.thumbnail((max_side, max_side), Image.Resampling.LANCZOS)
    buffer = io.BytesIO()
    preview.save(buffer, format="JPEG", quality=82, optimize=True)
    return buffer.getvalue()


def truncate_text(text: str, limit: int = MAX_TEXT_RESULT) -> tuple[str, bool]:
    """Skraca długi tekst wyniku; zwraca tekst i informację o skróceniu."""
    if len(text) <= limit:
        return text, False
    return text[:limit], True

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
