# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/agent-domain/src/nexus_agent/tools/environment_operations.py
# Responsibility:   Implements environment_operations.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl

"""Operacje narzędzia ``srodowisko``: po jednej funkcji na operację i tablica rozdzielająca."""

from __future__ import annotations

import io
import tempfile
import time
from collections.abc import Callable
from pathlib import Path
from typing import Any

from PIL import Image

from nexus_agent.programs import machine_catalog
from nexus_agent.tools.base import (
    ToolContext,
    ToolError,
    ToolResult,
    image_preview,
)
from nexus_agent.tools.environment_connection import (
    MAX_OUTPUT,
    SKIPPED,
    _ask,
    _save_in_project,
    extract_results,
    pack_chosen,
    pack_project,
    project_directory,
)
from nexus_agent.tools.environment_input import (
    MAX_INSTRUCTIONS,
    SYSTEM_NAME,
    WORK_DIRECTORY,
    EnvironmentInput,
    mark_known,
)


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


def _optional_project(ctx: ToolContext, name: str) -> Path | None:
    try:
        return project_directory(ctx, name)
    except ToolError:
        return None


def _without_paths(result: dict[str, Any]) -> dict[str, Any]:
    """Funkcja zwraca opis strefy dla modelu bez ścieżek serwera i bez cudzych identyfikatorów
    zadań."""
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


def _list(ctx: ToolContext, args: EnvironmentInput, database: dict[str, Any]) -> ToolResult:
    list_ = machine_catalog.machine_list(args.zone)
    if list_ is None:
        raise ToolError(f"Nie ma wykazu maszyny {args.zone} na tym serwerze.")
    return ToolResult(
        data=list_, summary=f"Wykaz maszyny {SYSTEM_NAME[args.zone]} ({list_['system']})"
    )


def _instructions(ctx: ToolContext, args: EnvironmentInput, database: dict[str, Any]) -> ToolResult:
    id_, content = machine_catalog.machine_instructions(args.zone)
    if not id_:
        raise ToolError(f"Nie ma instrukcji maszyny {args.zone} na tym serwerze.")
    mark_known(ctx.run_id, args.zone)
    data = {"strefa": args.zone, "instrukcja": id_, "tresc": content[:MAX_INSTRUCTIONS]}
    if len(content) > MAX_INSTRUCTIONS:
        data["ucieto"] = (
            f"instrukcja ma {len(content)} znaków; pokazano pierwsze {MAX_INSTRUCTIONS}"
        )
    return ToolResult(data=data, summary=f"Instrukcja maszyny {SYSTEM_NAME[args.zone]}")


def _state(ctx: ToolContext, args: EnvironmentInput, database: dict[str, Any]) -> ToolResult:
    result = _ask(ctx, {**database, "op": "stan"})
    return ToolResult(
        data=_without_paths(result),
        summary=f"Strefa {args.zone}: zajęte maszyny {len(result.get('sesje') or [])}"
        f" z {result.get('gniazda', 1)}",
    )


def _start(ctx: ToolContext, args: EnvironmentInput, database: dict[str, Any]) -> ToolResult:
    result = _ask(ctx, {**database, "op": "start", "czekaj_s": args.wait_s, "profil": args.profile})
    data = {**_without_paths(result)}
    if args.zone in ("windows", "linux"):
        data["katalog_pracy"] = WORK_DIRECTORY[args.zone]
    return ToolResult(
        data=data,
        summary=(
            f"{SYSTEM_NAME[args.zone]} gotowy ({result.get('start_s', '?')} s) — sesja z czystego "
            f"wzorca"
        ),
    )


def _end(ctx: ToolContext, args: EnvironmentInput, database: dict[str, Any]) -> ToolResult:
    result = _ask(ctx, {**database, "op": "koniec"})
    return ToolResult(data=result, summary="Sesja zakończona — maszyna i jej dane usunięte")


def _upload(ctx: ToolContext, args: EnvironmentInput, database: dict[str, Any]) -> ToolResult:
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


def _upload_program(
    ctx: ToolContext, args: EnvironmentInput, database: dict[str, Any]
) -> ToolResult:
    if not args.program.strip():
        raise ToolError("Podaj `program` (np. kod/bundletool albo nazwę polecenia).")
    result = _ask(ctx, {**database, "op": "przeslij-program", "program": args.program})
    location = result.get("w_maszynie") or result.get("w_urzadzeniu")
    return ToolResult(
        data=result, summary=f"Program {result.get('program')} w maszynie: {location}"
    )


def _command(ctx: ToolContext, args: EnvironmentInput, database: dict[str, Any]) -> ToolResult:
    if not args.command.strip():
        raise ToolError("Podaj `polecenie`.")
    output: list[str] = []
    request = {
        **database,
        "op": "polecenie",
        "polecenie": args.command,
        "czas_s": args.time_s,
        "pulpit": args.desktop,
    }
    result = _ask(ctx, request, output=output)
    text = "".join(output)
    data: dict[str, Any] = {**result}
    if len(text) > MAX_OUTPUT:
        data["wyjscie"] = "…" + text[-MAX_OUTPUT:]
        data["wyjscie_skrocone"] = True
    else:
        data["wyjscie"] = text
    project = _optional_project(ctx, args.project)
    if project is not None and text:
        stamp = time.strftime("%Y%m%d-%H%M%S")
        write = _save_in_project(
            project, f"wyniki-{args.zone}/dzienniki/polecenie-{stamp}.log", text.encode()
        )
        if write:
            data["dziennik_w_projekcie"] = write
    return ToolResult(
        data=data,
        summary="Uruchomione na pulpicie"
        if args.desktop
        else f"Polecenie zakończone, kod {result.get('kod')}",
    )


def _download(ctx: ToolContext, args: EnvironmentInput, database: dict[str, Any]) -> ToolResult:
    if not args.paths:
        raise ToolError("Podaj `sciezki` wyników.")
    directory = project_directory(ctx, args.project)
    with tempfile.TemporaryDirectory(dir=ctx.work_dir) as tmp:
        archive = Path(tmp) / "wyniki.tar.gz"
        with archive.open("wb") as file:
            result = _ask(
                ctx, {**database, "op": "pobierz", "sciezki": args.paths}, data_target=file
            )
        saved = extract_results(archive, directory / f"wyniki-{args.zone}")
    return ToolResult(
        data={**result, "katalog_w_projekcie": f"wyniki-{args.zone}", "pliki": saved[:200]},
        summary=f"Pobrano {len(saved)} plików do wyniki-{args.zone}/",
    )


def _screenshot(ctx: ToolContext, args: EnvironmentInput, database: dict[str, Any]) -> ToolResult:
    return _screen(ctx, args, database, {})


def _control(ctx: ToolContext, args: EnvironmentInput, database: dict[str, Any]) -> ToolResult:
    if not args.actions:
        raise ToolError("Podaj `akcje` sterowania.")
    result_data = _ask(ctx, {**database, "op": "sterowanie", "akcje": args.actions})
    time.sleep(0.7)
    return _screen(ctx, args, database, result_data)


def _install(ctx: ToolContext, args: EnvironmentInput, database: dict[str, Any]) -> ToolResult:
    if not args.file.strip():
        raise ToolError("Podaj `plik` (.apk albo .aab z przesłanych).")
    result = _ask(ctx, {**database, "op": "instaluj", "plik": args.file})
    return ToolResult(data=result, summary=f"Zainstalowano {result.get('pakiet') or args.file}")


def _launch(ctx: ToolContext, args: EnvironmentInput, database: dict[str, Any]) -> ToolResult:
    result = _ask(
        ctx, {**database, "op": "uruchom", "pakiet": args.package, "aktywnosc": args.activity}
    )
    time.sleep(1.5)
    return _screen(ctx, args, database, result)


def _log(ctx: ToolContext, args: EnvironmentInput, database: dict[str, Any]) -> ToolResult:
    request = {
        **database,
        "op": "dziennik",
        "pakiet": args.package,
        "linie": args.lines,
        "filtr": args.filter_,
    }
    result = _ask(ctx, request)
    text = str(result.get("dziennik") or "")
    project = _optional_project(ctx, args.project)
    if project is not None and text:
        stamp = time.strftime("%Y%m%d-%H%M%S")
        write = _save_in_project(
            project, f"wyniki-android/dzienniki/logcat-{stamp}.log", text.encode()
        )
        result["dziennik_w_projekcie"] = write
    if len(text) > MAX_OUTPUT:
        result["dziennik"] = "…" + text[-MAX_OUTPUT:]
    return ToolResult(
        data=result,
        summary=f"logcat: {result.get('linii')} wierszy"
        + (", są awarie" if result.get("awarie") else ""),
    )


def _ui_tree(ctx: ToolContext, args: EnvironmentInput, database: dict[str, Any]) -> ToolResult:
    result = _ask(ctx, {**database, "op": "ui"})
    return ToolResult(data=result, summary=f"Drzewo interfejsu: {result.get('liczba')} elementów")


Operation = Callable[[ToolContext, EnvironmentInput, dict[str, Any]], ToolResult]

#: Funkcja zwraca operacje narzędzia według nazwy z parametru ``operacja``.
OPERATIONS: dict[str, Operation] = {
    "wykaz": _list,
    "instrukcja": _instructions,
    "stan": _state,
    "start": _start,
    "koniec": _end,
    "przeslij": _upload,
    "przeslij_program": _upload_program,
    "polecenie": _command,
    "pobierz": _download,
    "ekran": _screenshot,
    "sterowanie": _control,
    "instaluj": _install,
    "uruchom": _launch,
    "dziennik": _log,
    "ui": _ui_tree,
}

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
