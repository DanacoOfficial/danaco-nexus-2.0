# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/agent-domain/src/nexus_agent/programs/machine_catalog.py
# Responsibility:   Implements machine_catalog.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl

"""Wykaz maszyn stref środowisk: opis, instrukcje i podział na strefy."""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

from nexus_agent.programs import catalog
from nexus_agent.programs.catalog import _ENGINE, SKILL_NAME, areas_for_instructions

# Sekcja obejmuje maszyny (strefy środowisk).

#: Wykaz maszyn stref środowisk jest generowany przez ``zbuduj_indeks.py`` katalogu serwera z
#: konfiguracji
#: usługi stref, ``WZORZEC-NARZEDZIA.md`` i frontmattera skilli maszyn — jedno źródło prawdy dla
#: sesji
#: kont serwera (serwer MCP ``danaco-programy``) i dla Nexusa.
MACHINE = Path(
    os.environ.get("DANACO_NEXUS_2_MACHINES", "/danaco-nexus/danaco-programs/catalog/vms.json")
)

#: Role usługi stref, w których pracuje Nexus (produkcja i przedsionek) — tylko ich limity widzi
#: agent. Rola przedsionka nazywa się w obecnym wykazie ``staging``, w dawnym ``przedsionek``.
DANACO_NEXUS_2_ROLE = {"nexus": "produkcja", "staging": "przedsionek", "przedsionek": "przedsionek"}

#: Stała odwzorowuje pola maszyny w obecnym formacie wykazu (``vms.json``) na pola dawnego
#: formatu (``maszyny.json``), których używa ten moduł.
MACHINE_FIELDS = {
    "description": "opis",
    "slots": "gniazda",
    "resources": "zasoby",
    "limits": "limity",
    "role_limits": "limity_rol",
    "permissions": "uprawnienia",
    "template": "wzorzec",
}
LIMIT_FIELDS = {
    "command_max_s": "polecenie_maks_s",
    "upload_max_mb": "przeslanie_maks_mb",
    "results_max_mb": "wyniki_maks_mb",
    "program_max_mb": "program_maks_mb",
    "session_max_s": "sesja_maks_s",
    "idle_s": "bezczynnosc_s",
    "tools": "narzedzia",
}


def _with_internal_fields(value: Any, fields: dict[str, str]) -> Any:
    """Funkcja zwraca słownik z dopisanymi polami dawnego formatu; inne wartości bez zmian."""
    if not isinstance(value, dict):
        return value
    result = dict(value)
    for field, internal in fields.items():
        if field in value and internal not in value:
            result[internal] = value[field]
    return result


def _normalized_machine(entry: dict[str, Any]) -> dict[str, Any]:
    result = _with_internal_fields(entry, MACHINE_FIELDS)
    result["limity"] = _with_internal_fields(result.get("limity"), LIMIT_FIELDS)
    result["wzorzec"] = _with_internal_fields(result.get("wzorzec"), LIMIT_FIELDS)
    roles = result.get("limity_rol")
    if isinstance(roles, dict):
        result["limity_rol"] = {
            role: _with_internal_fields(limits, LIMIT_FIELDS) for role, limits in roles.items()
        }
    return result


MACHINE_INTRO = """Maszyny (narzędzie srodowisko): prawdziwe systemy do budowy i testów aplikacji. \
Każda sesja startuje z czystego systemu i po operacji koniec znika cała — wyniki pobierasz \
wcześniej \
(pobierz). Szczegóły maszyny (programy w systemie i czego brakuje, dostęp, limity) daje srodowisko \
z operacją wykaz. Przed wejściem na maszynę (start i każda operacja poza stan, wykaz i instrukcja) \
obowiązkowo pobierz w tym zadaniu jej instrukcję: srodowisko z operacją instrukcja — bez niej \
srodowisko odrzuca operację."""


def machine(file: Path | None = None) -> dict[str, dict[str, Any]]:
    """Maszyny z ``vms.json`` (dawniej ``maszyny.json``): strefa — opis; pusty słownik, gdy wykazu
    nie ma albo jest nieczytelny."""
    try:
        data = json.loads((file or MACHINE).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    list_ = data.get("vms", data.get("maszyny")) if isinstance(data, dict) else None
    if not isinstance(list_, dict):
        return {}
    return {
        str(s): _normalized_machine(m)
        for s, m in list_.items()
        if isinstance(m, dict) and not _ENGINE.search(json.dumps(m))
    }


def machine_for_instructions(file: Path | None = None) -> str:
    """Funkcja zwraca wykaz maszyn dla agenta: zasady wejścia i każdą maszynę z jednym zdaniem
    opisu."""
    list_ = machine(file)
    if not list_:
        return ""
    rows = [MACHINE_INTRO, "", f"Maszyny ({len(list_)}):"]
    rows += [
        (
            f"- {zone} — {m.get('system', '')}, "
            f"{m.get('gniazda', '?')} maszyny: {m.get('opis', '')}"
        ).rstrip(": ")
        for zone, m in list_.items()
    ]
    return "\n".join(rows)


def _time(seconds: Any) -> str:
    if not isinstance(seconds, int) or isinstance(seconds, bool):
        return "?"
    if seconds % 3600 == 0:
        return f"{seconds // 3600} h"
    return f"{seconds // 60} min" if seconds % 60 == 0 else f"{seconds} s"


def machine_list(zone: str, file: Path | None = None) -> dict[str, Any] | None:
    """Funkcja zwraca szczegóły maszyny dla agenta: system, opis, dostęp, uprawnienia, limity
    Nexusa, programy i braki.

    Z opisu wzorca agent dostaje tabele (programy i ich stan), bez notatek administratora o
    odtwarzaniu wzorca. ``None``, gdy maszyny nie ma w wykazie.
    """
    m = machine(file).get(zone)
    if m is None:
        return None
    limity = m.get("limity") if isinstance(m.get("limity"), dict) else {}
    role = m.get("limity_rol") if isinstance(m.get("limity_rol"), dict) else {}
    pattern = m.get("wzorzec") if isinstance(m.get("wzorzec"), dict) else {}
    tables = "\n".join(
        w for w in str(pattern.get("narzedzia") or "").splitlines() if w.lstrip().startswith("|")
    )
    return {
        "strefa": zone,
        "system": m.get("system", ""),
        "opis": m.get("opis", ""),
        "dostep": (
            f"narzędzie srodowisko ze strefą {zone}; przed wejściem srodowisko z "
            f"operacją instrukcja"
        ),
        "maszyn": m.get("gniazda"),
        "pamiec": (m.get("zasoby") or {}).get("ram") if isinstance(m.get("zasoby"), dict) else None,
        "uprawnienia": m.get("uprawnienia") or "",
        "limity": {
            "polecenie": _time(limity.get("polecenie_maks_s")),
            "przeslanie_mb": limity.get("przeslanie_maks_mb"),
            "wyniki_mb": limity.get("wyniki_maks_mb"),
            "program_mb": limity.get("program_maks_mb"),
            **{
                f"sesja_{name}": (
                    f"{_time(r.get('sesja_maks_s'))}, bezczynność {_time(r.get('bezczynnosc_s'))}"
                )
                for role_name, name in DANACO_NEXUS_2_ROLE.items()
                if isinstance(r := role.get(role_name), dict)
            },
        },
        "programy_w_systemie": tables,
    }


def machine_instructions(
    zone: str, file: Path | None = None, skills_directory: Path | None = None
) -> tuple[str, str]:
    """(id skilla, treść ``SKILL.md``) maszyny; pusty id, gdy maszyny albo instrukcji nie ma."""
    m = machine(file).get(zone)
    id_ = str((m or {}).get("skill") or "")
    if not id_ or not SKILL_NAME.match(id_):
        return "", ""
    directory = skills_directory or catalog.SKILLS
    path = directory / id_ / "SKILL.md"
    try:
        if not path.resolve().is_relative_to(directory.resolve()):
            return "", ""
        return id_, path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return "", ""


def instructions_zone(skill_id: str, file: Path | None = None) -> str:
    """Strefa, której instrukcją jest skill ``id_skilla`` — ``program_instrukcja`` też zalicza
    maszynę."""
    return next((s for s, m in machine(file).items() if m.get("skill") == skill_id), "")


def knowledge_for_instructions(registry: Path | None = None) -> str:
    """Funkcja zwraca instrukcję serwera narzędzi: drzewo dziedzin programów i wykaz maszyn (strefy
    środowisk)."""
    return "\n\n".join(
        part for part in (areas_for_instructions(registry), machine_for_instructions()) if part
    )

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
