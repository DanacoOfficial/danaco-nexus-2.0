# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/agent-domain/src/nexus_agent/tools/common.py
# Responsibility:   Implements common.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl

"""Funkcje pomocnicze wspólne dla narzędzi: rodzaje plików, strony, konwersje."""

from __future__ import annotations

import contextlib
import fcntl
import logging
import os
import re
import time
import uuid
from collections.abc import Iterator
from pathlib import Path

import pymupdf
from PIL import Image, ImageOps

from nexus_agent.tools.base import FileRef, ToolContext, ToolError

Image.MAX_IMAGE_PIXELS = 400_000_000

logger = logging.getLogger(__name__)

#: Stała wskazuje plik blokady ciężkich modeli. Procesy robocze produkcji i przedsionka mają
#: prywatny
#: ``/tmp`` (``PrivateTmp``), a ``/dev/shm`` widzą oba — tylko tam blokada jest wspólna.
#: Zmienna ``DANACO_NEXUS_2_MODEL_LOCK`` przestawia go (testy nie mogą czekać na produkcję).
MODEL_LOCK = "/dev/shm/danaco-nexus-modele.lock"
#: Jak długo narzędzie czeka w kolejce na ciężki model, zanim się podda.
WAITING_ON_MODEL_S = 20 * 60

IMAGE_SUFFIXES = frozenset({".jpg", ".jpeg", ".png", ".tif", ".tiff", ".bmp", ".webp", ".gif"})
OFFICE_SUFFIXES = frozenset(
    {".doc", ".docx", ".odt", ".rtf", ".xls", ".xlsx", ".ods", ".csv", ".ppt", ".pptx", ".odp"}
)
TEXT_SUFFIXES = frozenset({".txt", ".md", ".json", ".xml", ".html", ".htm"})
AUDIO_SUFFIXES = frozenset({".mp3", ".wav", ".m4a", ".ogg", ".flac", ".aac"})
VIDEO_SUFFIXES = frozenset({".mp4", ".mov", ".mkv", ".avi", ".webm"})
ARCHIVE_SUFFIXES = frozenset({".zip"})


def file_kind(file: FileRef) -> str:
    """Rodzaj pliku: pdf, image, office, text, audio, video, archive, svg albo other."""
    suffix = file.suffix
    if suffix == ".pdf" or file.mime == "application/pdf":
        return "pdf"
    if suffix == ".svg":
        return "svg"
    if suffix in IMAGE_SUFFIXES or file.mime.startswith("image/"):
        return "image"
    if suffix in OFFICE_SUFFIXES:
        return "office"
    if suffix in TEXT_SUFFIXES or file.mime.startswith("text/"):
        return "text"
    if suffix in AUDIO_SUFFIXES or file.mime.startswith("audio/"):
        return "audio"
    if suffix in VIDEO_SUFFIXES or file.mime.startswith("video/"):
        return "video"
    if suffix in ARCHIVE_SUFFIXES:
        return "archive"
    return "other"


def parse_pages(spec: str | None, page_count: int) -> list[int]:
    """Zamienia opis stron (na przykład ``"1-3,5,8-"``) na indeksy od zera.

    Pusty opis oznacza wszystkie strony.
    """
    if not spec or spec.strip().lower() in {"all", "wszystkie", "*"}:
        return list(range(page_count))
    pages: list[int] = []
    for part in spec.replace(" ", "").split(","):
        if not part:
            continue
        match = re.fullmatch(r"(\d*)-(\d*)|(\d+)", part)
        if not match:
            raise ToolError(f"Nieprawidłowy zakres stron: {part!r}")
        if match.group(3):
            start = end = int(match.group(3))
        else:
            start = int(match.group(1) or 1)
            end = int(match.group(2) or page_count)
        if start < 1 or end > page_count or start > end:
            raise ToolError(f"Zakres {part!r} wykracza poza dokument ({page_count} stron).")
        pages.extend(range(start - 1, end))
    return list(dict.fromkeys(pages))


def open_image(path: Path) -> Image.Image:
    """Otwiera obraz z uwzględnieniem orientacji EXIF."""
    try:
        image = Image.open(path)
        image.load()
    except (OSError, Image.DecompressionBombError) as error:
        raise ToolError(f"Nie można odczytać obrazu: {error}") from error
    return ImageOps.exif_transpose(image)


def render_pdf_page(document: pymupdf.Document, index: int, max_side: int) -> Image.Image:
    """Renderuje stronę PDF tak, by dłuższy bok miał co najwyżej ``max_side`` pikseli."""
    page = document[index]
    scale = max_side / max(page.rect.width, page.rect.height)
    pixmap = page.get_pixmap(matrix=pymupdf.Matrix(scale, scale), alpha=False)
    return Image.frombytes("RGB", (pixmap.width, pixmap.height), pixmap.samples)


def libreoffice_convert(ctx: ToolContext, source: Path, target_format: str) -> Path:
    """Konwertuje dokument pakietem LibreOffice (tryb bezobsługowy).

    Każde wywołanie ma własny profil użytkownika, więc konwersje mogą
    przebiegać równolegle.
    """
    out_dir = ctx.output_path("lo").parent
    profile = ctx.work_dir / f"lo_profile_{uuid.uuid4().hex}"
    ctx.run_command(
        [
            "soffice",
            "--headless",
            "--norestore",
            "--nolockcheck",
            f"-env:UserInstallation={profile.as_uri()}",
            "--convert-to",
            target_format,
            "--outdir",
            str(out_dir),
            str(source),
        ],
        timeout=600,
    )
    extension = target_format.split(":")[0]
    produced = out_dir / f"{source.stem}.{extension}"
    if not produced.is_file():
        raise ToolError(f"LibreOffice nie utworzył pliku {extension.upper()} z {source.name}.")
    return produced


def as_pdf(ctx: ToolContext, file: FileRef) -> Path:
    """Funkcja zwraca ścieżkę PDF dla pliku (PDF bez zmian, dokument biurowy po konwersji)."""
    kind = file_kind(file)
    if kind == "pdf":
        return file.path
    if kind in {"office", "text"}:
        staged = ctx.output_path(file.name)
        staged.write_bytes(file.path.read_bytes())
        return libreoffice_convert(ctx, staged, "pdf")
    raise ToolError(f"Plik {file.name} nie jest dokumentem, który można potraktować jak PDF.")


def unique_name(name: str, used: set[str]) -> str:
    """Funkcja zwraca nazwę pliku niekolidującą z już użytymi (``nazwa (2).pdf``)."""
    candidate = name
    stem, suffix = Path(name).stem, Path(name).suffix
    counter = 2
    while candidate.lower() in used:
        candidate = f"{stem} ({counter}){suffix}"
        counter += 1
    used.add(candidate.lower())
    return candidate


def with_suffix(name: str, suffix: str, tag: str = "") -> str:
    """Funkcja zwraca nazwę wyniku na podstawie nazwy źródła, na przykład ``skan.jpg`` daje
    ``skan_OCR.pdf``."""
    stem = Path(name).stem
    return f"{stem}{tag}{suffix}"


def _open_lock(file: str) -> int:
    """Deskryptor pliku blokady; plik powstaje tylko wtedy, gdy go jeszcze nie ma.

    ``/dev/shm`` ma bit sticky, a przy ``fs.protected_regular`` jądro odmawia otwarcia
    z ``O_CREAT`` pliku innego konta, choć prawa na to pozwalają. Tak kolejka przestała
    działać dla usługi, gdy plik założyła sesja administratora. Bez ``O_CREAT`` otwarcie
    istniejącego pliku przechodzi.

    Nowy plik dostaje prawa 0644 niezależnie od umask. ``flock`` działa na deskryptorze
    otwartym tylko do odczytu, więc pozostałym kontom (produkcja, przedsionek, sesja
    administratora) wystarcza prawo odczytu. Zapisu do wspólnego pliku w ``/dev/shm`` żadne
    z nich nie potrzebuje, a prawa 0666 pozwalały na to każdemu kontu serwera. Blokada zostaje
    w ``/dev/shm``: ``RuntimeDirectory`` albo ``/run`` rozdzieliłyby wspólną kolejkę na osobne.
    """
    try:
        return os.open(file, os.O_RDONLY)
    except FileNotFoundError:
        handle = os.open(file, os.O_RDONLY | os.O_CREAT, 0o644)
        with contextlib.suppress(OSError):
            os.fchmod(handle, 0o644)
        return handle


@contextlib.contextmanager
def heavy_model(ctx: ToolContext, co: str) -> Iterator[None]:
    """Wyłączność na ciężki model: naraz liczy jeden generator obrazu, muzyki albo głosu.

    Jeden model zajmuje 4–17 GB pamięci i wszystkie wątki procesora, a wolnej pamięci
    serwer ma 23–39 GB. Dwa naraz wypychają usługi z pamięci albo kończą się zabiciem
    procesu, więc następne zlecenie czeka w kolejce i mówi o tym w postępie. Blokada
    ``flock`` znika razem z procesem — awaria nie zostawia jej zajętej.
    """
    file = os.environ.get("DANACO_NEXUS_2_MODEL_LOCK", MODEL_LOCK)
    try:
        handle = _open_lock(file)
    except OSError as error:
        # Bez wspólnego pliku blokady narzędzie pracuje bez kolejki: wolniej, ale działa.
        logger.warning("Kolejka ciężkich modeli nie działa (%s): %s — liczę bez niej", file, error)
        yield
        return
    try:
        start = time.monotonic()
        waits = False
        while True:
            try:
                fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
                break
            except BlockingIOError:
                ctx.check_cancelled()
                if not waits:
                    ctx.progress(
                        f"{co}: czekam w kolejce — serwer kończy inne zlecenie tego rodzaju…"
                    )
                    waits = True
                if time.monotonic() - start > WAITING_ON_MODEL_S:
                    raise ToolError(
                        f"{co}: serwer od {WAITING_ON_MODEL_S // 60} minut liczy inne zlecenia "
                        "tego rodzaju. Spróbuj ponownie za kilka minut."
                    ) from None
                time.sleep(2)
        yield
    finally:
        # Zamknięcie deskryptora zwalnia blokadę.
        os.close(handle)


def safe_name(name: str, default: str) -> str:
    """Nazwa pliku wynikowego bez ścieżki i znaków spoza nazwy (``../`` odpada)."""
    clean = re.sub(r"[^\w\- ]+", "_", name).strip(" ._-")
    return clean[:60] or default

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
