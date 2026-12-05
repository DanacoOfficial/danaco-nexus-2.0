# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           tools/release-pipeline/src/nexus_releases/gate/checks/accessibility.py
# Responsibility:   Implements accessibility.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Kontrole „Dostępność” i „Lighthouse”: dostępność (axe, pa11y-ci) i Lighthouse na ścieżkach z `[accessibility]`."""

from __future__ import annotations

import json
import re
from pathlib import Path

from ..context import Context
from ..registry import check
from ..result import Outcome
from ..run import run_command, tool_version
from .commands import tail
from .pages import Pages, load_pages, preview_server

AXE_ERROR_IMPACTS = ("serious", "critical")
AXE_TAGS = "wcag2a,wcag2aa,wcag22aa"
CHROME_FLAGS = "--headless --no-sandbox"
APP_THRESHOLDS = {"performance": 0.85, "accessibility": 0.95, "best-practices": 0.95}
APP_SEO_THRESHOLD = 0.90
WEBSITE_THRESHOLD = 1.0
WEBSITE_ID = "website"


def _axe_violations(file: Path) -> list[str]:
    if not file.is_file():
        return []
    results = json.loads(file.read_text(encoding="utf-8"))
    results = results if isinstance(results, list) else [results]
    return [
        f"{result.get('url', '?')}: {n['id']} ({n['impact']}), elementów: {len(n['nodes'])}"
        for result in results
        for n in result.get("violations", [])
        if n.get("impact") in AXE_ERROR_IMPACTS
    ]


def _axe(context: Context, urls: list[str]) -> list[str]:
    notes: list[str] = []
    for number, url in enumerate(urls):
        name = f"axe-{number}.json"
        file = context.work_dir / name
        command = [
            "axe",
            url,
            "--tags",
            AXE_TAGS,
            "--dir",
            str(context.work_dir),
            "--save",
            name,
        ]
        result = run_command(command, context.directory)
        violations = _axe_violations(file)
        if violations:
            notes += [f"axe: {n}" for n in violations]
        elif not file.is_file():
            notes.append(f"axe {url} (kod {result.code}): {tail(result.output)}")
    return notes


def _pa11y(context: Context, urls: list[str]) -> list[str]:
    config = context.work_dir / "pa11yci.json"
    settings = {
        "standard": "WCAG2AA",
        "chromeLaunchConfig": {"args": ["--no-sandbox"]},
    }
    config.write_text(json.dumps({"defaults": settings, "urls": urls}), encoding="utf-8")
    result = run_command(["pa11y-ci", "--config", str(config)], context.directory)
    if result.ok:
        return []
    return [f"pa11y-ci (kod {result.code}): {tail(result.output, 800)}"]


@check(21, "Dostępność", profiles={"web"})
def accessibility(context: Context) -> Outcome:
    pages = load_pages(context)
    if pages is None:
        return Outcome.skipped("brak [accessibility] paths")
    urls = pages.urls()
    with preview_server(context, pages):
        notes = _axe(context, urls) + _pa11y(context, urls)
    version = tool_version("axe", context.directory)
    return Outcome.from_notes("axe, pa11y-ci", notes, version, pages=len(urls))


def _url_pattern(url: str) -> str:
    return re.escape(url) + "$"


def lighthouse_config(context: Context, pages: Pages) -> dict[str, object]:
    website = str(context.release["id"]) == WEBSITE_ID
    thresholds = (
        dict.fromkeys(APP_THRESHOLDS, WEBSITE_THRESHOLD) if website else dict(APP_THRESHOLDS)
    )
    assertions = {
        f"categories:{category}": ["error", {"minScore": threshold}]
        for category, threshold in thresholds.items()
    }
    matrix: list[dict[str, object]] = [{"matchingUrlPattern": ".*", "assertions": assertions}]
    seo_threshold = WEBSITE_THRESHOLD if website else APP_SEO_THRESHOLD
    public = pages.paths if website else pages.public
    for path in public:
        url = pages.url.rstrip("/") + path
        matrix.append(
            {
                "matchingUrlPattern": _url_pattern(url),
                "assertions": {"categories:seo": ["error", {"minScore": seo_threshold}]},
            }
        )
    return {
        "ci": {
            "collect": {
                "url": pages.urls(),
                "numberOfRuns": 1,
                "settings": {"chromeFlags": CHROME_FLAGS},
            },
            "assert": {"assertMatrix": matrix},
            "upload": {"target": "filesystem", "outputDir": "results"},
        }
    }


@check(22, "Lighthouse", profiles={"web"})
def lighthouse(context: Context) -> Outcome:
    pages = load_pages(context)
    if pages is None:
        return Outcome.skipped("brak [accessibility] paths")
    file = context.work_dir / "lighthouserc.json"
    file.write_text(json.dumps(lighthouse_config(context, pages)), encoding="utf-8")
    with preview_server(context, pages):
        result = run_command(["lhci", "autorun", f"--config={file}"], context.work_dir)
    notes = [] if result.ok else [f"lhci (kod {result.code}): {tail(result.output, 1200)}"]
    return Outcome.from_notes(
        "lhci", notes, tool_version("lhci", context.directory), pages=len(pages.paths)
    )

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
