# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/agent-domain/src/nexus_agent/programs/listing.py
# Responsibility:   Implements listing.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl

"""Polecenie ``agent-programs``: programy serwera i ich opisy wprost z rejestru katalogu programów.

agent-programs                  działy i liczba programów w każdym
agent-programs <fraza>          programy, których nazwa, opis albo „kiedy używać” zawiera frazę
                                (albo wszystkie jej słowa)
agent-programs -d <dział>       programy jednego działu
agent-programs -p <nazwa>       pełny wpis: ścieżka, do czego, kiedy używać, wywołanie, instrukcja
agent-programs -z               zasoby (nie programy): modele, kroje, ikony, grafika, 3D, dźwięki
"""

from __future__ import annotations

import difflib
import glob
import json
import os
import sys
import unicodedata
from typing import Any

from nexus_agent.programs.catalog import registry_tools

PROGRAMS_DIR = os.environ.get("DANACO_PROGRAMY", "/danaco-nexus/danaco-programs")
REGISTRY_DIR = os.environ.get("DANACO_REJESTR_PROGRAMOW", "/danaco-nexus/danaco-programs/catalog/registry")
SKILLS_DIR = os.environ.get("DANACO_SKILLE_PROGRAMOW", "/danaco-nexus/danaco-programs/catalog/skills")
#: Stała zawiera nazwy działów katalogu serwera (pole ``category`` rejestru) do wykazu działów.
CATEGORIES = {
    "3d": "3D i CAD",
    "ai": "Modele AI",
    "audio": "Dźwięk i mowa",
    "code": "Kod i języki",
    "content": "Treści i język",
    "danaco": "Programy Danaco",
    "data": "Dane",
    "devops": "DevOps i system",
    "diagnostics": "Diagnostyka",
    "documents": "Dokumenty",
    "graphics": "Grafika",
    "images": "Zdjęcia i obrazy",
    "mail": "Poczta",
    "security": "Bezpieczeństwo",
    "servers": "Serwery",
    "tests": "Testy i przeglądarki",
    "video": "Wideo",
    "web": "Web",
    "inne": "Inne",
}

#: Funkcja zwraca zasoby (nie programy) względem katalogu programów.
RESOURCES = [
    ("models", "modele AI według dziedzin (mowa, lektor, obraz, wideo, muzyka, tekst, 3D)"),
    (
        "assets/kroje",
        "kroje pisma do projektów (manifest.json); na strony: pyftsubset i fonttools (woff2)",
    ),
    ("assets/web", "ikony (Iconify i 3D), kroje web, lottie, kit sekcji stron, szablony i bloki"),
    ("assets/web-biblioteki", "biblioteki npm do stron i aplikacji (manifest.json)"),
    ("assets/3d", "modele, tekstury i materiały PBR (manifest.json)"),
    ("assets/grafika", "ilustracje i awatary, gradienty, mockupy, tekstury, wzory (manifest.json)"),
    ("assets/media", "dźwięki, muzyka, przejścia, zasoby Blendera (manifest.json)"),
    ("assets/motion", "krzywe i efekty, lottie, shadery, tła WebGL (manifest.json)"),
    (
        "assets/sceny-mockupow",
        "sceny mockupów BlenderProc: grafika klienta na obiekcie, render do PNG",
    ),
    ("assets/stock-api", "wolne materiały z sieci: Openverse, NASA, Jamendo, Internet Archive"),
    ("assets/wzorce", "wzorcowe konfiguracje (lefthook.yml)"),
    ("security/semgrep/reguly", "reguły Semgrep dla wszystkich języków"),
    ("code/python/srodowiska", "środowiska Pythona per dziedzina: polecenia python-<nazwa>"),
]

Entry = dict[str, Any]


def fold(text: str) -> str:
    """Funkcja zwraca tekst bez polskich znaków diakrytycznych i wielkich liter — do
    wyszukiwania."""
    text = unicodedata.normalize("NFKD", text.replace("ł", "l").replace("Ł", "L"))
    return "".join(char for char in text if not unicodedata.combining(char)).lower()


def registry_entries() -> list[Entry]:
    """Wpisy rejestru, których plik istnieje na dysku."""
    entries: list[Entry] = []
    for path in sorted(glob.glob(os.path.join(REGISTRY_DIR, "*.json"))):
        with open(path, encoding="utf-8") as handle:
            for entry in registry_tools(json.load(handle)):
                if os.path.exists(entry.get("sciezka", "")):
                    entries.append(entry)
    return entries


def skill_files() -> dict[str, str]:
    """Funkcja zwraca nazwę polecenia — plik SKILL.md z pełną instrukcją (indeks skilli)."""
    try:
        with open(os.path.join(SKILLS_DIR, "indeks.json"), encoding="utf-8") as handle:
            skills = json.load(handle).get("skille", {})
    except (OSError, ValueError):
        return {}
    mapping: dict[str, str] = {}
    for name, skill in skills.items():
        path = os.path.join(SKILLS_DIR, name, "SKILL.md")
        if os.path.exists(path):
            for command in skill.get("polecenia", []) or [name]:
                mapping.setdefault(command, path)
    return mapping


def _category(entry: Entry) -> str:
    return str(entry.get("dzial") or entry.get("kategoria") or "")


def row(entry: Entry) -> str:
    return f"{entry['polecenie']:<28} {entry.get('do_czego', '')}"


def when_to_use(entry: Entry) -> str:
    value = entry.get("kiedy_uzywac") or []
    return "; ".join(value) if isinstance(value, list) else str(value)


def match_weight(entry: Entry, key: str, words: list[str]) -> int | None:
    """Ranga trafienia (mniejsza = lepsza); ``None``, gdy wpis nie pasuje do frazy."""
    name = fold(entry["polecenie"])
    description = fold(entry.get("do_czego", ""))
    usage = fold(when_to_use(entry))
    if key == name:
        return 0
    if key in name:
        return 1
    if key in description:
        return 2
    if key in usage:
        return 3
    if all(word in f"{name} {description} {usage}" for word in words):
        return 4
    return None


def search(entries: list[Entry], phrase: str) -> list[Entry]:
    """Najpierw cała fraza w nazwie, opisie i „kiedy używać”, potem wpisy ze wszystkimi
    jej słowami."""
    words = fold(phrase).split()
    if not words:
        return []
    key = " ".join(words)
    hits = []
    for entry in entries:
        weight = match_weight(entry, key, words)
        if weight is not None:
            hits.append((weight, entry["polecenie"].lower(), entry))
    return [entry for _, _, entry in sorted(hits, key=lambda hit: (hit[0], hit[1]))]


def similar_names(entries: list[Entry], phrase: str) -> list[Entry]:
    """Wpisy o nazwie podobnej do frazy — podpowiedź przy literówce."""
    by_name = {fold(entry["polecenie"]): entry for entry in entries}
    return [by_name[name] for name in difflib.get_close_matches(fold(phrase), by_name, n=5)]


def full_entry(entry: Entry, skills: dict[str, str]) -> str:
    fields = [
        ("polecenie", entry["polecenie"]),
        ("ścieżka", entry.get("sciezka", "")),
        ("dział", CATEGORIES.get(_category(entry), _category(entry))),
        ("do czego", entry.get("do_czego", "")),
        ("kiedy używać", when_to_use(entry)),
        ("kiedy nie", "; ".join(entry.get("kiedy_NIE_uzywac") or [])),
        ("wywołanie", entry.get("wywolanie", "")),
        ("instrukcja", skills.get(entry["polecenie"], "")),
    ]
    return "\n".join(f"{label + ':':<14} {value}" for label, value in fields if value)


def print_summary(entries: list[Entry]) -> int:
    counts: dict[str, int] = {}
    for entry in entries:
        category = entry.get("dzial") or entry.get("kategoria") or "inne"
        counts[category] = counts.get(category, 0) + 1
    print(f"Programy serwera Danaco: {len(entries)} (rejestr: {REGISTRY_DIR})")
    for code in [*CATEGORIES, *sorted(set(counts) - set(CATEGORIES))]:
        if counts.get(code):
            print(f"  {code:<15} {CATEGORIES.get(code, code):<24} {counts[code]}")
    print(
        "\nagent-programs <fraza> — szukanie po nazwie i opisie; -p <nazwa> — pełny wpis; "
        "-d <dział>; -z — zasoby"
    )
    return 0


def print_resources() -> int:
    present = [
        (os.path.join(PROGRAMS_DIR, directory), description)
        for directory, description in RESOURCES
        if os.path.isdir(os.path.join(PROGRAMS_DIR, directory))
    ]
    width = max((len(path) for path, _ in present), default=0)
    for path, description in present:
        print(f"{path:<{width}}  {description}")
    return 0


def print_category(entries: list[Entry], name: str) -> int:
    chosen = [entry for entry in entries if _category(entry) == name]
    if not chosen:
        print(f"Nie ma działu „{name}”. Działy: {', '.join(CATEGORIES)}", file=sys.stderr)
        return 1
    for entry in sorted(chosen, key=lambda item: item["polecenie"].lower()):
        print(row(entry))
    return 0


def print_program(entries: list[Entry], name: str) -> int:
    chosen = [entry for entry in entries if entry["polecenie"] == name] or [
        entry for entry in entries if fold(entry["polecenie"]) == fold(name)
    ]
    if not chosen:
        similar = (search(entries, name) or similar_names(entries, name))[:10]
        print(f"Nie ma programu „{name}”." + (" Podobne:" if similar else ""), file=sys.stderr)
        for entry in similar:
            print(f"  {row(entry)}", file=sys.stderr)
        return 1
    skills = skill_files()
    print("\n\n".join(full_entry(entry, skills) for entry in chosen))
    return 0


def print_search(entries: list[Entry], phrase: str) -> int:
    hits = search(entries, phrase)
    if hits:
        for entry in hits:
            print(row(entry))
        return 0
    print(
        f"Brak programów dla „{phrase}”. Spróbuj innego słowa albo `agent-programs -d <dział>`.",
        file=sys.stderr,
    )
    similar = similar_names(entries, phrase)
    if similar:
        print("Podobne nazwy:", file=sys.stderr)
        for entry in similar:
            print(f"  {row(entry)}", file=sys.stderr)
    return 1


def main(argv: list[str] | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    entries = registry_entries()
    if not args:
        return print_summary(entries)
    if args[0] in ("-h", "--help"):
        print((__doc__ or "").strip())
        return 0
    if args[0] == "-z":
        return print_resources()
    if args[0] in ("-d", "-p"):
        if len(args) < 2:
            what = "dział" if args[0] == "-d" else "nazwę programu"
            print(
                f"agent-programs {args[0]}: podaj {what} (agent-programs -h — pomoc)",
                file=sys.stderr,
            )
            return 2
        name = " ".join(args[1:])
        return print_category(entries, name) if args[0] == "-d" else print_program(entries, name)
    return print_search(entries, " ".join(args))


if __name__ == "__main__":
    sys.exit(main())

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
