# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           tools/release-pipeline/src/nexus_releases/gate/checks/testing_other.py
# Responsibility:   Implements testing_other.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Przebiegi testów Go, Rust i Node (vitest, `node --test`)."""

from __future__ import annotations

import json
import re
from pathlib import Path

from ..context import Context
from ..run import CommandResult, run_command
from .commands import project_tool, tail
from .test_outcome import SuiteRun

CARGO_RESULT = re.compile(
    r"test result: \w+\. (\d+) passed; (\d+) failed; (\d+) ignored;.*?(\d+) filtered out"
)
GO_TOTAL_COVERAGE = re.compile(r"total:\s+\(statements\)\s+([\d.]+)%")
NODE_COVERAGE = re.compile(r"^# all files\s*\|\s*([\d.]+)\s*\|", re.MULTILINE)
NODE_COUNT = re.compile(r"^# (tests|pass|fail|skipped|todo|cancelled) (\d+)$", re.MULTILINE)
VITEST_CONFIGS = (
    "vitest.config.ts",
    "vitest.config.mts",
    "vitest.config.js",
    "vitest.config.mjs",
)


def _without_tests(language: str, result: CommandResult) -> SuiteRun:
    suite_run = SuiteRun(language, 0, code=result.code, output=tail(result.output))
    suite_run.notes.append(
        f"{language}: nie udało się zebrać testów (kod {result.code}): {suite_run.output}"
    )
    return suite_run


def _go_events(output: str) -> list[dict[str, str]]:
    events = []
    for line in output.splitlines():
        if line.startswith("{"):
            events.append(json.loads(line))
    return events


def _go_coverage(context: Context, profile: Path) -> float | None:
    if not profile.is_file():
        return None
    result = run_command(
        ["go", "tool", "cover", f"-func={profile}"], context.directory, limit_s=120
    )
    hit = GO_TOTAL_COVERAGE.search(result.output)
    return float(hit.group(1)) if hit else None


def run_go(context: Context) -> SuiteRun:
    items = run_command(
        ["go", "test", "-list", ".*", "./..."], context.directory, limit_s=context.test_timeout_s
    )
    if not items.ok:
        return _without_tests("go", items)
    collected = sum(1 for w in items.output.splitlines() if re.match(r"(Test|Example|Fuzz)\w*$", w))
    profile = context.work_dir / "coverage-go.out"
    result = run_command(
        ["go", "test", "-json", f"-coverprofile={profile}", "./..."],
        context.directory,
        limit_s=context.test_timeout_s,
    )
    counters = {"pass": 0, "fail": 0, "skip": 0}
    for event in _go_events(result.output):
        if event.get("Test") and "/" not in event["Test"] and event["Action"] in counters:
            counters[event["Action"]] += 1
    return SuiteRun(
        "go",
        collected,
        passed=counters["pass"],
        failed=counters["fail"],
        skipped=counters["skip"],
        code=result.code,
        output=tail(result.output),
        coverage=_go_coverage(context, profile),
    )


def run_cargo(context: Context) -> SuiteRun:
    items = run_command(
        ["cargo", "test", "--", "--list"], context.directory, limit_s=context.test_timeout_s
    )
    if not items.ok:
        return _without_tests("rust", items)
    collected = sum(1 for w in items.output.splitlines() if w.endswith(": test"))
    result = run_command(["cargo", "test"], context.directory, limit_s=context.test_timeout_s)
    passed = failed = skipped = 0
    for passed_text, failed_text, ignored_text, _ in CARGO_RESULT.findall(result.output):
        passed += int(passed_text)
        failed += int(failed_text)
        skipped += int(ignored_text)
    return SuiteRun(
        "rust",
        collected,
        passed=passed,
        failed=failed,
        skipped=skipped,
        code=result.code,
        output=tail(result.output),
    )


def _has_vitest(context: Context) -> bool:
    if any((context.directory / name).is_file() for name in VITEST_CONFIGS):
        return True
    manifest = context.directory / "package.json"
    if not manifest.is_file():
        return False
    data = json.loads(manifest.read_text(encoding="utf-8"))
    return "vitest" in {**data.get("dependencies", {}), **data.get("devDependencies", {})}


def run_vitest(context: Context) -> SuiteRun:
    report = context.work_dir / "vitest.json"
    coverage = context.work_dir / "coverage-vitest"
    command = [project_tool(context, "vitest"), "run", "--reporter=json", f"--outputFile={report}"]
    command += ["--coverage.enabled", "--coverage.reporter=json-summary"]
    command += [f"--coverage.reportsDirectory={coverage}"]
    result = run_command(command, context.directory, limit_s=context.test_timeout_s)
    if not report.is_file():
        return _without_tests("node", result)
    data = json.loads(report.read_text(encoding="utf-8"))
    summary = coverage / "coverage-summary.json"
    percent = None
    if summary.is_file():
        percent = float(json.loads(summary.read_text())["total"]["lines"]["pct"])
    return SuiteRun(
        "node",
        data["numTotalTests"],
        passed=data["numPassedTests"],
        failed=data["numFailedTests"],
        skipped=data.get("numPendingTests", 0) + data.get("numTodoTests", 0),
        code=result.code,
        output=tail(result.output),
        coverage=percent,
    )


def run_node_test(context: Context) -> SuiteRun:
    command = ["node", "--test", "--experimental-test-coverage", "--test-reporter=tap"]
    result = run_command(command, context.directory, limit_s=context.test_timeout_s)
    counts = {name: int(count) for name, count in NODE_COUNT.findall(result.output)}
    if "tests" not in counts:
        return _without_tests("node", result)
    coverage = NODE_COVERAGE.search(result.output)
    return SuiteRun(
        "node",
        counts["tests"],
        passed=counts.get("pass", 0),
        failed=counts.get("fail", 0) + counts.get("cancelled", 0),
        skipped=counts.get("skipped", 0) + counts.get("todo", 0),
        code=result.code,
        output=tail(result.output),
        coverage=float(coverage.group(1)) if coverage else None,
    )


def run_node(context: Context) -> SuiteRun:
    return run_vitest(context) if _has_vitest(context) else run_node_test(context)

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
