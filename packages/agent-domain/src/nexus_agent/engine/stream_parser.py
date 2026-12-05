# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/agent-domain/src/nexus_agent/engine/stream_parser.py
# Responsibility:   Implements stream_parser.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl

"""Tłumaczenie wyników i tekstów strumienia CLI na treść zdarzeń interfejsu."""

from __future__ import annotations

import contextlib
import json
import re
from datetime import UTC, datetime
from typing import Any

from nexus_agent.engine.cli_constants import (
    AUTH_PATTERNS,
    BUILTIN_RESULT_CHARS,
    LIMIT_PATTERNS,
    RATE_LIMIT_WARN,
)


def strip_images(content: Any) -> Any:
    """Funkcja zwraca treść wyniku narzędzia bez danych obrazów (do zapisu w historii)."""
    if not isinstance(content, list):
        return content
    stripped = []
    for part in content:
        if isinstance(part, dict) and part.get("type") == "image":
            stripped.append({"type": "text", "text": "[podgląd obrazu]"})
        else:
            stripped.append(part)
    return stripped


def truncate_content(content: Any, limit: int = BUILTIN_RESULT_CHARS) -> Any:
    """Skraca długie wyniki narzędzi wbudowanych (na przykład treść odczytanego pliku) przed
    zapisem."""
    if isinstance(content, str):
        return content if len(content) <= limit else content[:limit] + "…"
    if isinstance(content, list):
        return [
            {**part, "text": truncate_content(part["text"], limit)}
            if isinstance(part, dict) and isinstance(part.get("text"), str)
            else part
            for part in strip_images(content)
        ]
    return content


def result_text(block: dict[str, Any]) -> str:
    """Funkcja zwraca tekst bloku ``tool_result`` (pierwsza część tekstowa albo cały napis)."""
    content = block.get("content")
    if isinstance(content, str):
        return content
    return "\n".join(
        part.get("text", "")
        for part in content or []
        if isinstance(part, dict) and part.get("type") == "text"
    )


#: Pola wyniku narzędzia, które trafiają do czatu obok podsumowania (kod odmowy i cel przejścia do
#: planów).
DENIAL_FIELDS = ("kod", "plany")


GUEST_DENIAL_CODE = "gosc"


def denial_data(block: dict[str, Any]) -> dict[str, str] | None:
    """Funkcja zwraca kod i cel przejścia z wyniku odmowy dla konta próbnego (``browser_*``),
    inaczej ``None``.

    Czat pokazuje przy takim kroku przycisk „Zobacz plany”; reszta wyniku zostaje po stronie
    serwera.
    """
    try:
        payload = json.loads(result_text(block))
    except (json.JSONDecodeError, TypeError):
        return None
    result = payload.get("result") if isinstance(payload, dict) else None
    if not isinstance(result, dict) or result.get("kod") != GUEST_DENIAL_CODE:
        return None
    return {
        field: str(result[field]) for field in DENIAL_FIELDS if isinstance(result.get(field), str)
    }


def parse_tool_result(block: dict[str, Any]) -> tuple[str, list[dict[str, Any]]]:
    """Funkcja zwraca podsumowanie i pliki wynikowe z bloku ``tool_result`` narzędzia Nexusa."""
    content = block.get("content")
    if isinstance(content, str):
        text = content
    else:
        text = next(
            (
                part.get("text", "")
                for part in content or []
                if isinstance(part, dict) and part.get("type") == "text"
            ),
            "",
        )
    if block.get("is_error"):
        return text.removeprefix("Błąd: ").strip()[:2000], []
    try:
        payload = json.loads(text)
    except (json.JSONDecodeError, TypeError):
        return text[:2000], []
    if not isinstance(payload, dict):
        return text[:2000], []
    files = [
        {
            "id": item["file_id"],
            "name": item.get("name", ""),
            "mime": item.get("mime", ""),
            "size": item.get("size_bytes", 0),
        }
        for item in payload.get("output_files") or []
        if isinstance(item, dict) and item.get("file_id")
    ]
    return str(payload.get("summary") or "")[:2000], files


def builtin_summary(name: str, block: dict[str, Any]) -> str:
    """Krótki opis wyniku narzędzia wbudowanego CLI (bez przepisywania całej treści)."""
    text = result_text(block).strip()
    if block.get("is_error"):
        return re.sub(r"</?tool_use_error>", "", text)[:500] or "Błąd narzędzia"
    lines = [line for line in text.splitlines() if line.strip()]
    if name == "Read":
        return f"Odczytano {len(lines)} wierszy"
    if name in ("Write", "Edit", "MultiEdit", "NotebookEdit"):
        return "Zapisano zmiany"
    if name in ("Glob", "Grep"):
        if not lines or lines[0].lower().startswith("no "):
            return "Brak wyników"
        return f"Wyników: {len(lines)}"
    if name == "WebFetch":
        return "Odczytano stronę"
    if name == "WebSearch":
        return "Wyszukano w sieci"
    if name == "Bash":
        return "\n".join(lines[-6:])[-600:] or "Wykonano"
    return (lines[0] if lines else "")[:300]


def agent_output(text: str) -> str:
    """Wynik podagenta bez metadanych CLI (identyfikator agenta, zużycie)."""
    text = re.sub(r"<usage>.*?</usage>", "", text, flags=re.DOTALL)
    lines = [line for line in text.splitlines() if not line.strip().lower().startswith("agentid:")]
    return "\n".join(lines).strip()[:2000]


def friendly_error(text: str) -> str:
    """Funkcja zwraca komunikat błędu pokazywany użytkownikowi.

    Użytkownik ma widzieć wyłącznie to, co dotyczy jego accounts. Stan kont silnika, ich limity
    i sposób logowania są sprawą operatora: trafiają do dziennika, nie na ekran. Inaczej
    tester zamiast „spróbuj za chwilę” dostaje informację, ile zostało cudzego limitu.
    """
    lowered = text.lower()
    if any(pattern in lowered for pattern in LIMIT_PATTERNS):
        return "Usługa jest chwilowo przeciążona. Zadanie można ponowić za kilka minut."
    if any(pattern in lowered for pattern in AUTH_PATTERNS):
        return "Usługa jest chwilowo niedostępna. Pracujemy nad przywróceniem jej działania."
    return "Zadanie nie zostało ukończone. Spróbuj ponownie; jeśli wróci, napisz do nas."


def input_preview(raw: Any) -> dict[str, Any]:
    """Funkcja zwraca skrócony opis parametrów narzędzia do wyświetlenia w interfejsie."""
    if not isinstance(raw, dict):
        return {}
    preview: dict[str, Any] = {}
    for key, value in raw.items():
        text = json.dumps(value, ensure_ascii=False)
        preview[key] = value if len(text) <= 200 else text[:200] + "…"
    return preview


def rate_limit_warning(info: dict[str, Any]) -> str:
    """Funkcja zwraca ostrzeżenie o wyczerpywaniu limitu konta (pusty napis, gdy daleko do
    limitu)."""
    windows = info.get("unifiedWindows") if isinstance(info.get("unifiedWindows"), dict) else {}
    labels = {"five_hour": "5-godzinnego", "seven_day": "tygodniowego"}
    worst: tuple[float, str, Any] | None = None
    for key, window in windows.items():
        if not isinstance(window, dict):
            continue
        try:
            utilization = float(window.get("utilization") or 0)
        except (TypeError, ValueError):
            continue
        if worst is None or utilization > worst[0]:
            worst = (utilization, labels.get(key, key), window.get("resetsAt"))
    status = str(info.get("status") or "allowed")
    if status != "allowed" and worst is None:
        return "Konto Claude osiągnęło limit użycia – zadania mogą czekać na odnowienie limitu."
    if worst is None or (worst[0] < RATE_LIMIT_WARN and status == "allowed"):
        return ""
    reset = ""
    if isinstance(worst[2], int | float):
        reset = f" (odnowienie: {local_time(worst[2])})"
    return f"Wykorzystano {round(worst[0] * 100)}% limitu {worst[1]} konta Claude{reset}."


def local_time(timestamp: float) -> str:
    moment = datetime.fromtimestamp(timestamp, UTC)
    with contextlib.suppress(Exception):
        from zoneinfo import ZoneInfo

        moment = moment.astimezone(ZoneInfo("Europe/Warsaw"))
    return moment.strftime("%d.%m %H:%M")

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
