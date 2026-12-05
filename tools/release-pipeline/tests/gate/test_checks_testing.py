# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           tools/release-pipeline/tests/gate/test_checks_testing.py
# Responsibility:   Implements test_checks_testing.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Kontrole „Testy”, „Liczba testów” i „Pokrycie”: testy, liczba testów, pokrycie."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from nexus_releases.gate.checks import testing_other
from nexus_releases.gate.checks.testing_pytest import collected_count, failed_tests, summary
from nexus_releases.gate.run import CommandResult

from .conftest import check_notes, check_result

PYTHON = ["python"]
MODULE = "def add(a, b):\n    return a + b\n\n\ndef unused():\n    return 0\n"
TESTS = (
    "from module import add\n\n\ndef test_a():\n    assert add(1, 2) == 3\n\n\n"
    "def test_b():\n    assert add(2, 2) == 4\n"
)
FILES = {
    "module.py": MODULE,
    "tests/test_module.py": TESTS,
    "pytest.ini": "[pytest]\npythonpath = .\n",
}


def counts(report, number):
    return next(w.counts for w in report.checks if w.number == number)


def test_python_green_with_counts_and_coverage(create_repository, run_checks) -> None:
    report = run_checks(create_repository(FILES, PYTHON), 16, 17, 18)
    assert check_result(report, 16) == "green", check_notes(report, 16)
    assert check_result(report, 17) == "green", check_notes(report, 17)
    assert check_result(report, 18) == "green", check_notes(report, 18)
    assert counts(report, 17) == {"collected": 2, "deselected": 0, "executed": 2}
    assert 0 < counts(report, 18)["coverage_python"] <= 100


def test_failed_test(create_repository, run_checks) -> None:
    files = FILES | {"tests/test_module.py": TESTS.replace("== 4", "== 5")}
    report = run_checks(create_repository(files, PYTHON), 16)
    assert check_result(report, 16) == "red"
    assert "niezaliczone" in check_notes(report, 16)


def test_missing_tests_is_red(create_repository, run_checks) -> None:
    report = run_checks(create_repository({"module.py": MODULE}, PYTHON), 16)
    assert check_result(report, 16) == "red"


def test_silent_deselection_via_environment_variable(
    create_repository, run_checks, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("PYTEST_ADDOPTS", "--deselect tests/test_module.py::test_b")
    report = run_checks(create_repository(FILES, PYTHON), 16, 17)
    assert check_result(report, 17) == "red"
    assert "oczekiwano 2" in check_notes(report, 17)


def test_explicit_deselection_in_nexus_release(create_repository, run_checks) -> None:
    extra = '\n[tests]\ndeselect = ["tests/test_module.py::test_b"]\n'
    report = run_checks(create_repository(FILES, PYTHON, extra), 16, 17)
    assert check_result(report, 17) == "green", check_notes(report, 17)
    assert counts(report, 17) == {"collected": 2, "deselected": 1, "executed": 1}


def test_count_without_test_run(create_repository, run_checks) -> None:
    report = run_checks(create_repository(FILES, PYTHON), 17)
    assert check_result(report, 17) == "red"


def _registry(root: Path, coverage: float) -> Path:
    version = "20261001-100000-aaaaaaaa"
    component = root / "apps" / "sample"
    (component / "versions" / version).mkdir(parents=True)
    (component / "channels").mkdir()
    (component / "channels" / "internal").symlink_to(component / "versions" / version)
    manifest = {"gate": {"coverage": {"python": coverage}}}
    (component / "versions" / version / "manifest.json").write_text(json.dumps(manifest))
    return root


@pytest.mark.parametrize(("sample_base", "expected"), [(10.0, "green"), (100.0, "red")])
def test_ratchet_coverage(create_repository, run_checks, tmp_path, sample_base, expected) -> None:
    releases_dir = _registry(tmp_path / "releases_dir", sample_base)
    report = run_checks(create_repository(FILES, PYTHON), 16, 18, releases_dir=releases_dir)
    assert check_result(report, 18) == expected, check_notes(report, 18)


def test_registry_without_version_sets_no_threshold(
    create_repository, run_checks, tmp_path
) -> None:
    (tmp_path / "empty" / "apps" / "sample" / "channels").mkdir(parents=True)
    report = run_checks(create_repository(FILES, PYTHON), 16, 18, releases_dir=tmp_path / "empty")
    assert check_result(report, 18) == "green"


GO_MOD = "module sample\n\ngo 1.22\n"
GO_CODE = "package sample\n\nfunc Dodaj(a, b int) int { return a + b }\n"
GO_TEST = (
    'package sample\n\nimport "testing"\n\nfunc TestDodaj(t *testing.T) {\n'
    '\tif Dodaj(1, 2) != 3 {\n\t\tt.Fatal("zle")\n\t}\n}\n\n'
    'func TestPomin(t *testing.T) { t.Skip("brak") }\n'
)


def test_go_tests_count_and_coverage(create_repository, run_checks) -> None:
    files = {"go.mod": GO_MOD, "a.go": GO_CODE, "a_test.go": GO_TEST}
    report = run_checks(create_repository(files, ["go"]), 16, 17, 18)
    assert check_result(report, 16) == "green", check_notes(report, 16)
    assert check_result(report, 17) == "green", check_notes(report, 17)
    assert counts(report, 17)["collected"] == 2
    assert counts(report, 18)["coverage_go"] == 100.0


def test_go_failed(create_repository, run_checks) -> None:
    files = {"go.mod": GO_MOD, "a.go": GO_CODE.replace("a + b", "a - b"), "a_test.go": GO_TEST}
    assert check_result(run_checks(create_repository(files, ["go"]), 16), 16) == "red"


CARGO = {
    "Cargo.toml": '[package]\nname = "sample"\nversion = "0.1.0"\nedition = "2021"\n',
    "src/lib.rs": "#[cfg(test)]\nmod t {\n    #[test]\n    fn a() {\n        assert_eq!(1 + 1, 2);\n    }\n}\n",
}


def test_rust_tests(create_repository, run_checks) -> None:
    report = run_checks(create_repository(CARGO, ["rust"]), 16, 17)
    assert check_result(report, 16) == "green", check_notes(report, 16)
    assert counts(report, 17)["executed"] == 1


def test_node_test_runner(create_repository, run_checks) -> None:
    files = {
        "a.test.mjs": 'import test from "node:test";\nimport assert from "node:assert";\n'
        'test("a", () => assert.equal(1, 1));\ntest("b", { skip: true }, () => {});\n'
    }
    report = run_checks(create_repository(files, ["node"]), 16, 17, 18)
    assert check_result(report, 16) == "green", check_notes(report, 16)
    assert counts(report, 17) == {"collected": 2, "deselected": 0, "executed": 2}
    assert check_result(report, 18) == "green", check_notes(report, 18)
    assert "coverage_node" in counts(report, 18)


def test_pytest_parsers() -> None:
    assert collected_count("a\n2598 tests collected in 3.20s\n") == 2598
    assert collected_count("5/10 tests collected (5 deselected) in 1s") == 5
    assert collected_count("no tests collected in 0.01s") is None
    pytest_result = "1 failed, 1735 passed, 38 skipped, 1 deselected, 15 warnings in 200.66s"
    assert summary(pytest_result) == {
        "failed": 1,
        "passed": 1735,
        "skipped": 38,
        "deselected": 1,
    }
    assert summary("brak podsumowania") == {}
    report = (
        "=== short test summary info ===\n"
        "FAILED tests/test_a.py::test_x - AssertionError: 1 != 2\n"
        "ERROR tests/test_b.py::test_y - RuntimeError\n"
        "FAILED tests/test_a.py::test_x - AssertionError: 1 != 2\n"
        "1 failed, 1 error, 3 passed in 0.10s"
    )
    assert failed_tests(report) == ["tests/test_a.py::test_x", "tests/test_b.py::test_y"]
    assert failed_tests("3 passed in 0.10s") == []


def test_vitest_read_report_json_and_coverage(
    create_repository, run_checks, monkeypatch: pytest.MonkeyPatch
) -> None:
    def fake_vitest(command, directory, **_options):
        arguments = {a.split("=", 1)[0]: a.split("=", 1)[-1] for a in command}
        Path(arguments["--outputFile"]).write_text(
            json.dumps(
                {
                    "numTotalTests": 5,
                    "numPassedTests": 3,
                    "numFailedTests": 1,
                    "numPendingTests": 1,
                    "numTodoTests": 0,
                }
            ),
            encoding="utf-8",
        )
        coverage = Path(arguments["--coverage.reportsDirectory"])
        coverage.mkdir(parents=True)
        (coverage / "coverage-summary.json").write_text(
            json.dumps({"total": {"lines": {"pct": 87.5}}}), encoding="utf-8"
        )
        return CommandResult(1, "")

    monkeypatch.setattr(testing_other, "run_command", fake_vitest)
    repo = create_repository({"vitest.config.ts": "export default {};\n"}, ["node"])
    report = run_checks(repo, 16, 17, 18)
    assert check_result(report, 16) == "red"
    assert check_result(report, 17) == "green", check_notes(report, 17)
    assert counts(report, 18)["coverage_node"] == 87.5


def test_vitest_without_report_is_red(
    create_repository, run_checks, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(
        testing_other, "run_command", lambda *_a, **_k: CommandResult(1, "MISSING DEPENDENCY")
    )
    repo = create_repository({"vitest.config.ts": "export default {};\n"}, ["node"])
    report = run_checks(repo, 16)
    assert check_result(report, 16) == "red"
    assert "MISSING DEPENDENCY" in check_notes(report, 16)


@pytest.mark.parametrize(
    ("installed", "expected"), [(True, "node_modules/.bin/vitest"), (False, "vitest")]
)
def test_vitest_comes_from_project_node_modules(
    create_repository, run_checks, monkeypatch: pytest.MonkeyPatch, installed, expected
) -> None:
    called: list[str] = []

    def record(command, directory, **_options):
        called.append(command[0])
        return CommandResult(1, "")

    monkeypatch.setattr(testing_other, "run_command", record)
    files = {"vitest.config.ts": "export default {};\n"}
    if installed:
        files["node_modules/.bin/vitest"] = "#!/bin/sh\n"
    run_checks(create_repository(files, ["node"]), 16)
    assert called and called[0].endswith(expected)

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
