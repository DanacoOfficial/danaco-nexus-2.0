# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/agent-domain/src/nexus_agent/tools/vendor_assets.py
# Responsibility:   Implements vendor_assets.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl

"""Zasoby z cudzych serwerów ściągnięte do strony użytkownika.

Gotowe szablony wczytują skrypty, arkusze i zdjęcia z CDN-ów — w przeglądzie kolekcji
48 z 81 zbudowanych szablonów. Każde takie odwołanie ma dwa skutki: strona
nie działa bez internetu, a przeglądarka odwiedzającego łączy się z cudzym serwerem, więc
jego adres IP trafia do jego właściciela (patrz rejestr czynności, CZ-15).

Narzędzie przechodzi szkic strony, pobiera te pliki na serwer i podmienia odwołania na
własne. Kroje Google zostają poza narzędziem: serwer ma te same rodziny w repozytorium krojów,
więc agent wycina z nich podzbiór (pyftsubset przez ``run_program``) zamiast pobierać z Google.

Bezpieczeństwo: adresy przechodzą przez ``check_url`` (tylko http/https, tylko publiczne
adresy IP — bez sieci lokalnej), pobieranie ma limit rozmiaru i czasu, a zapis idzie przez
``SiteStore``, który dopuszcza wyłącznie znane typy plików.
"""

from __future__ import annotations

import hashlib
import re
from pathlib import PurePosixPath
from typing import Any
from urllib.parse import unquote, urlsplit

from pydantic import Field

from nexus_agent.creative.site_rules import ALLOWED_SUFFIXES, SiteError
from nexus_agent.creative.sites import site_store
from nexus_agent.research.web_safety import (
    BlockedAddressError,
    FetchError,
    check_url,
    safe_client,
)
from nexus_agent.tools.base import (
    ToolContext,
    ToolError,
    ToolInput,
    ToolResult,
    registry,
)

#: Katalog w szkicu, do którego trafiają pobrane pliki.
DIRECTORY = "zewnetrzne"
#: Ile najwyżej plików pobieramy w jednym wywołaniu.
MAX_FILES = 60
#: Stała określa limit jednego pliku. Biblioteki z CDN-ów mieszczą się w tym z zapasem.
MAX_BYTES = 8 * 1024 * 1024
DOWNLOAD_TIME_S = 25

#: Wzorzec wykrywa adres zasobu wczytywanego przez stronę. Liczy się element, nie sam atrybut:
#: ``href``
#: na ``<link>`` to arkusz do pobrania, ``href`` na ``<a>`` to odsyłacz w treści — tego
#: drugiego nie wolno ściągać ani podmieniać, bo to cudza strona, a nie zasób.
ADDRESS_IN_ATTRIBUTE = re.compile(
    r"""<(?:script|img|source|iframe|video|audio)\b[^>]*?\s(?:src|poster|data-src)\s*=\s*["']"""
    r"""(https?://[^"']+)"""
    r"""|<link\b[^>]*?\shref\s*=\s*["'](https?://[^"']+)""",
    re.IGNORECASE,
)
ADDRESS_IN_STYLE = re.compile(r"""url\(\s*["']?(https?://[^"')]+)""", re.IGNORECASE)
#: Serwery pomijane: kroje Google agent przenosi z repozytorium krojów serwera (pyftsubset).
GOOGLE_FONTS = ("fonts.googleapis.com", "fonts.gstatic.com")


def _addresses(content: str) -> list[str]:
    """Funkcja zwraca adresy zasobów wczytywanych z sieci, w kolejności wystąpienia, bez
    powtórzeń."""
    result: list[str] = []
    from_attributes = [
        match.group(1) or match.group(2) for match in ADDRESS_IN_ATTRIBUTE.finditer(content)
    ]
    for address in from_attributes + ADDRESS_IN_STYLE.findall(content):
        clean = address.strip().rstrip("\\")
        host = urlsplit(clean).hostname or ""
        if host.endswith(GOOGLE_FONTS):
            continue
        if clean not in result:
            result.append(clean)
    return result


def _local_name(address: str) -> str:
    """Funkcja zwraca ścieżkę w szkicu dla pobranego pliku: ``zewnetrzne/<serwer>/<nazwa>``.

    Nazwa bierze się z adresu, ale przechodzi przez sito dozwolonych znaków — szkic strony
    nie przyjmie pliku z zapytaniem, ukośnikiem wstecznym ani polską literą w nazwie.
    """
    parts = urlsplit(address)
    host = re.sub(r"[^a-z0-9.-]", "-", (parts.hostname or "serwer").lower())
    name = unquote(PurePosixPath(parts.path).name) or "plik"
    name = re.sub(r"[^A-Za-z0-9._-]", "-", name).strip("-._") or "plik"
    if "." not in name:
        name = f"{name}.txt"
    return f"{DIRECTORY}/{host}/{name}"


def _unique_name(address: str) -> str:
    """Funkcja zwraca nazwę pliku z krótkim skrótem adresu, gdy zwykła nazwa jest już zajęta.

    Dwa adresy z tego samego serwera często mają tę samą nazwę pliku (``lib@1/app.js``
    i ``lib@2/app.js``, wiele plików ``style.css``); bez skrótu drugi plik nadpisałby pierwszy,
    a oba odwołania wskazywałyby jeden plik.
    """
    path = PurePosixPath(_local_name(address))
    digest = hashlib.sha256(address.encode("utf-8")).hexdigest()[:8]
    return str(path.with_name(f"{path.stem}-{digest}{path.suffix}"))


def _fetch(address: str) -> bytes:
    """Zawartość pliku spod adresu; błąd zrozumiały dla użytkownika zamiast wyjątku httpx."""
    try:
        checked = check_url(address)
    except BlockedAddressError as error:
        raise ToolError(str(error)) from error
    with safe_client(timeout=DOWNLOAD_TIME_S) as client:
        try:
            response = client.get(checked)
        except Exception as error:
            raise ToolError(f"Nie udało się pobrać {address[:120]}: {error}") from error
    if response.status_code >= 400:
        raise ToolError(f"Serwer odpowiedział {response.status_code} na {address[:120]}.")
    data = response.content
    if len(data) > MAX_BYTES:
        raise ToolError(
            f"Plik spod {address[:80]} ma {len(data) // 1024} kB (limit {MAX_BYTES // 1024} kB)."
        )
    return data


class ResourcesInput(ToolInput):
    site: str = Field(
        description="Adres strony użytkownika, której zasoby ściągamy na serwer.", max_length=80
    )
    limit: int = Field(
        default=MAX_FILES,
        ge=1,
        le=MAX_FILES,
        description="Ile plików najwyżej pobrać w tym wywołaniu.",
    )


def _download_all(
    ctx: ToolContext, store: Any, site: str, queue: list[str], limit: int
) -> tuple[dict[str, str], list[dict[str, str]]]:
    """Pobiera zasoby do strony; zwraca odwzorowanie adres — plik w stronie i pominięte pozycje."""
    mapping: dict[str, str] = {}
    skipped: list[dict[str, str]] = []
    for address in queue[:limit]:
        ctx.check_cancelled()
        target = _local_name(address)
        if target in mapping.values() or store.resolve(site, target, False) is not None:
            target = _unique_name(address)
        if PurePosixPath(target).suffix.lower() not in ALLOWED_SUFFIXES:
            skipped.append({"adres": address, "powod": "typ pliku, którego strona nie przyjmuje"})
            continue
        ctx.progress(f"Pobieram {address[:90]}")
        try:
            data = _fetch(address)
            store.write_bytes(site, target, data)
        except (ToolError, SiteError, FetchError) as error:
            skipped.append({"adres": address, "powod": str(error)[:160]})
            continue
        mapping[address] = target
    return mapping, skipped


def _replace_references(
    store: Any, site: str, contents: dict[str, str], mapping: dict[str, str]
) -> int:
    """Podmienia w plikach strony adresy zewnętrzne na własne; zwraca liczbę zmienionych plików.

    Dłuższe adresy idą pierwsze: adres będący początkiem innego (``a.js`` i ``a.js?v=2``)
    podmieniony wcześniej uszkodziłby dłuższy.
    """
    replaced = 0
    ordered = sorted(mapping.items(), key=lambda item: len(item[0]), reverse=True)
    for path, content in contents.items():
        prefix = "../" * path.count("/")
        new = content
        for address, target in ordered:
            new = new.replace(address, f"{prefix}{target}")
        if new != content:
            store.write_text(site, path, new)
            replaced += 1
    return replaced


@registry.register(
    "site_vendor_assets",
    """Ściąga na nasz serwer wszystko, co Twoja strona bierze z cudzych serwerów.
Dotyczy skryptów i arkuszy z CDN-ów oraz zdjęć ze stocków; odwołania w kodzie strony zostają
podmienione na własne.""",
    ResourcesInput,
)
def site_vendor_assets(ctx: ToolContext, args: ResourcesInput) -> ToolResult:
    store = site_store(ctx.settings, ctx.owner_id)
    if not store.exists(args.site):
        raise ToolError(f"Nie ma strony „{args.site}”. Najpierw załóż ją w module Strony.")

    paths = [
        position["path"]
        for position in store.list_files(args.site)
        if position["path"].lower().endswith((".html", ".htm", ".css"))
    ]
    contents = {path: store.read_text(args.site, path) for path in paths}
    queue: list[str] = []
    for content in contents.values():
        for address in _addresses(content):
            if address not in queue:
                queue.append(address)
    if not queue:
        raise ToolError(
            f"Strona „{args.site}” nie wczytuje niczego z cudzych serwerów (poza krojami Google — "
            "te przenosisz z repozytorium krojów serwera przez run_program i pyftsubset)."
        )

    mapping, skipped = _download_all(ctx, store, args.site, queue, args.limit)
    if not mapping:
        reasons = "; ".join(f"{p['adres'][:60]} — {p['powod']}" for p in skipped[:3])
        raise ToolError(f"Nie udało się pobrać żadnego z tych plików. {reasons}")

    replaced = _replace_references(store, args.site, contents, mapping)
    result_data: dict[str, Any] = {
        "site": args.site,
        "pobranych": len(mapping),
        "plikow_podmienionych": replaced,
        "katalog": DIRECTORY,
        "zostalo_w_sieci": max(0, len(queue) - args.limit),
    }
    if skipped:
        result_data["pominiete"] = skipped[:10]
    message = (
        f"Strona „{args.site}”: pobrano {len(mapping)} plików z cudzych serwerów, "
        f"podmieniono odwołania w {replaced} plikach."
    )
    if skipped:
        message += f" Nie udało się przy {len(skipped)} — patrz „pominiete”."
    if result_data["zostalo_w_sieci"]:
        message += f" Poza limitem zostało {result_data['zostalo_w_sieci']} — wywołaj jeszcze raz."
    return ToolResult(result_data, message)


__all__ = ["site_vendor_assets"]

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
